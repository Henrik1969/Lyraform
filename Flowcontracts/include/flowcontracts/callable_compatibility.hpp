#pragma once

#include <flowcontracts/json.hpp>
#include <algorithm>
#include <functional>
#include <map>
#include <set>

namespace flowcontracts {

// Check the relation between existing callable and operand identities. This
// supplements numeric range/conversion and record construction validation.
inline void validate_callable_compatibility(const json::Value& raw) {
    using namespace json;
    const std::string path = "$.lowering_plan";
    const auto& plan = object(raw, path);
    if (integer(required(plan, "version", path), path) != 2) return;
    const auto text = [&](const Object& item, const char* key) {
        const auto* value = optional(item, key);
        return value ? string(*value, path) : std::string{};
    };
    const auto number = [&](const Object& item, const char* key) -> Integer {
        const auto* value = optional(item, key);
        return value ? integer(*value, path) : -1;
    };
    const auto identity = [&](const Object& item, const char* key) {
        if (std::string_view(key) == "return_type")
            if (const auto* projection = optional(item, "result_projection"))
                return text(object(*projection, path), "carrier_type");
        if (text(item, "kind") == "record_project") {
            const auto& result = object(required(item, "result_type", path), path);
            return text(result, "kind") == "record"
                ? std::string("record:") + std::to_string(number(result, "symbol_id"))
                : text(result, "name");
        }
        const auto record = number(item, "record_symbol_id");
        if (record >= 0) return std::string("record:") + std::to_string(record);
        const auto type = text(item, key);
        return type == "bool" ? std::string("Bool") : type;
    };
    std::map<Integer, const Object*> functions;
    std::map<Integer, const Object*> parameters_by_symbol;
    for (const auto& entry : array(required(plan, "functions", path), path)) {
        const auto& function = object(entry, path);
        if (!functions.emplace(number(function, "symbol_id"), &function).second)
            throw Error(path, "duplicate callable identity");
        for (const auto& raw_parameter : array(required(function, "parameters", path), path)) {
            const auto& parameter = object(raw_parameter, path);
            parameters_by_symbol.emplace(number(parameter, "symbol_id"), &parameter);
        }
    }
    const auto compatible = [&](const Object& operand, const Object& expected,
                                const char* key, const std::string& where) {
        std::string projection;
        if (text(operand, "kind") == "identifier")
            if (const auto parameter = parameters_by_symbol.find(number(operand, "symbol_id"));
                parameter != parameters_by_symbol.end())
                projection = text(*parameter->second, "input_projection");
        if (projection != text(expected, "input_projection"))
            throw Error(where, "callable input projection does not match its declared boundary");
        if (identity(operand, "type") != identity(expected, key))
            throw Error(where, "callable operand does not match its declared type identity");
    };
    const auto arguments = [&](const Object& call, const Array& operands, const std::string& where) {
        const auto found = functions.find(number(call, "callee_symbol_id"));
        if (found == functions.end() && number(call, "callee_symbol_id") < 0 && text(call, "callee") == "length") {
            if (operands.size() != 1 || text(object(operands.front(), where), "kind") != "identifier" ||
                !text(object(operands.front(), where), "type").starts_with("list<"))
                throw Error(where, "list length requires its admitted list operand");
            return;
        }
        if (found == functions.end()) throw Error(where, "callable identity is absent");
        const auto& parameters = array(required(*found->second, "parameters", where), where);
        if (operands.size() != parameters.size()) throw Error(where, "callable argument count mismatch");
        for (std::size_t i = 0; i < operands.size(); ++i)
            compatible(object(operands[i], where), object(parameters[i], where), "type", where);
    };
    std::function<void(const Value&, const std::string&, unsigned)> inspect;
    inspect = [&](const Value& value, const std::string& where, unsigned depth) {
        if (depth >= 256) throw Error(where, "callable operand depth exceeded");
        if (const auto* entries = std::get_if<Array>(&value)) {
            for (const auto& entry : *entries) inspect(entry, where, depth + 1);
        } else if (const auto* item = std::get_if<Object>(&value)) {
            const auto kind = text(*item, "kind"), type = text(*item, "type");
            if (type == "ordinary_record" && kind != "record_value" &&
                kind != "record_construct" && kind != "record_project" && kind != "call_result")
                throw Error(where, "record value requires its canonical typed operand form");
            if (kind == "integer_literal") {
                const std::set<std::string> integers{"int32", "int64", "c_int", "c_long", "c_ulong", "c_size_t"};
                // Existing opaque ABI carriers may have an explicit null
                // initializer. Their nullable/resource rules remain with ABI
                // validation; a Boolean, float or text is not such a carrier.
                const std::set<std::string> non_pointer{"Bool", "bool", "Text", "string", "c_string",
                    "float", "float16", "float32", "float64", "float128", "c_double"};
                const bool null_carrier = text(*item, "value") == "0" && !type.empty() &&
                    !non_pointer.count(type) && type != "ordinary_record";
                if (!integers.count(type) && !null_carrier)
                    throw Error(where, "integer literal cannot acquire a noninteger type label");
            }
            if (kind == "bool_literal" && type != "Bool" && type != "bool")
                throw Error(where, "boolean literal type mismatch");
            if (kind == "float_literal" && type != "float64" && type != "float" && type != "c_double")
                throw Error(where, "floating literal type mismatch");
            if (kind == "string_literal" && type != "Text" && type != "c_string")
                throw Error(where, "string literal type mismatch");
            if (kind == "call_result") {
                const auto found = functions.find(number(*item, "callee_symbol_id"));
                if (found == functions.end()) throw Error(where, "call result identity is absent");
                compatible(*item, *found->second, "return_type", where);
                if (const auto* nested = optional(*item, "arguments"))
                    arguments(*item, array(*nested, where), where);
            }
            for (const auto& [key, child] : *item) { (void)key; inspect(child, where, depth + 1); }
        }
    };
    std::size_t index = 0;
    for (const auto& entry : array(required(plan, "operations", path), path)) {
        const auto where = path + ".operations[" + std::to_string(index++) + "]";
        const auto& operation = object(entry, where);
        const auto& operands = array(required(operation, "operands", where), where);
        inspect(operands, where, 0);
        if (text(operation, "kind") == "call") arguments(operation, operands, where);
        if (text(operation, "kind") == "external_call" || text(operation, "kind") == "text_outcome") {
            const auto& provider = object(required(operation, "provider", where), where);
            const auto signature = text(provider, "parameter_types");
            std::size_t start = 0, count = 0;
            while (start < signature.size()) {
                const auto end = signature.find(',', start);
                const auto type = signature.substr(start, end == std::string::npos ? end : end - start);
                if (count >= operands.size()) throw Error(where, "provider argument count mismatch");
                compatible(object(operands[count++], where), Object{{"type", type}}, "type", where);
                if (end == std::string::npos) break;
                start = end + 1;
            }
            if (count != operands.size()) throw Error(where, "provider argument count mismatch");
        }
        if (text(operation, "kind") == "return_value") {
            const auto found = functions.find(number(operation, "function_symbol_id"));
            if (found != functions.end() && !boolean(required(*found->second, "entry", where), where)) {
                if (operands.size() != 1) throw Error(where, "callable return operand count mismatch");
                compatible(object(operands.front(), where), *found->second, "return_type", where);
            }
        }
    }
    // Independently supplied artifacts must not reintroduce the generic
    // identifier bypass closed by source admission. Only parameters and prior
    // value definitions establish availability; child definitions do not escape.
    if (text(plan, "status") != "ready") return;
    using Block = std::pair<Integer, Integer>;
    std::map<Block, std::vector<const Object*>> blocks;
    for (const auto& entry : array(required(plan, "operations", path), path)) {
        const auto& operation = object(entry, path);
        blocks[{number(operation, "function_symbol_id"), number(operation, "block_id")}].push_back(&operation);
    }
    for (auto& [block, operations] : blocks) {
        (void)block;
        std::stable_sort(operations.begin(), operations.end(), [&](const Object* a, const Object* b) {
            return std::make_pair(number(*a, "statement_id"), number(*a, "id")) <
                std::make_pair(number(*b, "statement_id"), number(*b, "id"));
        });
    }
    std::function<void(const Value&, const std::set<Integer>&, unsigned)> reads;
    reads = [&](const Value& raw, const std::set<Integer>& available, unsigned depth) {
        if (depth >= 256) throw Error(path, "value availability depth exceeded");
        if (const auto* item = std::get_if<Object>(&raw)) {
            const auto kind = text(*item, "kind");
            if ((kind == "identifier" || kind == "record_value" || kind == "index" ||
                 (kind == "call" && text(*item, "intrinsic") == "list_length")) &&
                !available.count(number(*item, "symbol_id")))
                throw Error(path, "operand read lacks a dominating value definition");
            for (const auto& [key, child] : *item) { (void)key; reads(child, available, depth + 1); }
        } else if (const auto* items = std::get_if<Array>(&raw))
            for (const auto& child : *items) reads(child, available, depth + 1);
    };
    std::set<Block> visited;
    std::function<void(Block, std::set<Integer>, unsigned)> walk;
    walk = [&](Block block, std::set<Integer> available, unsigned depth) {
        if (depth >= 256 || !visited.insert(block).second)
            throw Error(path, "value availability control blocks are cyclic or shared");
        for (const auto* operation : blocks[block]) {
            reads(required(*operation, "operands", path), available, 0);
            if (text(*operation, "kind") == "value_definition")
                available.insert(number(*operation, "result_symbol_id"));
            if (text(*operation, "kind") == "branch" || text(*operation, "kind") == "loop")
                for (const auto* key : {"then_block_id", "else_block_id", "body_block_id"}) {
                    const auto child = number(*operation, key);
                    if (child >= 0) walk({block.first, child}, available, depth + 1);
                }
        }
    };
    for (const auto& [symbol, function] : functions) {
        if (number(*function, "body_block_id") < 0) continue;
        std::set<Integer> parameters;
        for (const auto& value : array(required(*function, "parameters", path), path))
            parameters.insert(number(object(value, path), "symbol_id"));
        walk({symbol, number(*function, "body_block_id")}, std::move(parameters), 0);
    }
}

} // namespace flowcontracts
