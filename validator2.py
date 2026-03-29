#!/usr/bin/env python3
"""validator2 - Composable data validation with error accumulation."""
import sys, re

class ValidationResult:
    def __init__(self, errors=None, value=None):
        self.errors = errors or []
        self.value = value
        self.valid = len(self.errors) == 0
    
    def __bool__(self):
        return self.valid
    
    def __repr__(self):
        return f"Valid({self.value})" if self.valid else f"Invalid({self.errors})"

class Validator:
    def __init__(self, fn, msg="validation failed"):
        self._fn = fn
        self._msg = msg
    
    def validate(self, value):
        try:
            result = self._fn(value)
            if result is True or result is None:
                return ValidationResult(value=value)
            elif result is False:
                return ValidationResult(errors=[self._msg])
            elif isinstance(result, str):
                return ValidationResult(errors=[result])
            return ValidationResult(value=value)
        except Exception as e:
            return ValidationResult(errors=[str(e)])
    
    def __and__(self, other):
        """Combine validators (both must pass)."""
        def combined(value):
            r1 = self.validate(value)
            r2 = other.validate(value)
            errors = r1.errors + r2.errors
            return ValidationResult(errors=errors, value=value)
        v = Validator(lambda x: True)
        v.validate = combined
        return v
    
    def __or__(self, other):
        """Either validator must pass."""
        def either(value):
            r1 = self.validate(value)
            if r1.valid:
                return r1
            r2 = other.validate(value)
            if r2.valid:
                return r2
            return ValidationResult(errors=r1.errors + r2.errors, value=value)
        v = Validator(lambda x: True)
        v.validate = either
        return v

# Built-in validators
def required(msg="required"):
    return Validator(lambda v: v is not None and v != "", msg)

def min_length(n, msg=None):
    return Validator(lambda v: len(v) >= n, msg or f"min length {n}")

def max_length(n, msg=None):
    return Validator(lambda v: len(v) <= n, msg or f"max length {n}")

def matches(pattern, msg=None):
    return Validator(lambda v: bool(re.match(pattern, str(v))), msg or f"must match {pattern}")

def min_val(n, msg=None):
    return Validator(lambda v: v >= n, msg or f"min value {n}")

def max_val(n, msg=None):
    return Validator(lambda v: v <= n, msg or f"max value {n}")

def one_of(values, msg=None):
    return Validator(lambda v: v in values, msg or f"must be one of {values}")

def email(msg="invalid email"):
    return matches(r'^[^@]+@[^@]+\.[^@]+$', msg)

def schema(rules):
    """Validate a dict against a schema of {field: validator}."""
    def validate_schema(data):
        errors = []
        for field, validator in rules.items():
            value = data.get(field)
            result = validator.validate(value)
            if not result.valid:
                for e in result.errors:
                    errors.append(f"{field}: {e}")
        return ValidationResult(errors=errors, value=data)
    v = Validator(lambda x: True)
    v.validate = validate_schema
    return v

def test():
    # Basic
    v = required() & min_length(3) & max_length(10)
    assert v.validate("hello").valid
    assert not v.validate("").valid
    assert not v.validate("ab").valid
    assert not v.validate("a" * 11).valid
    
    # Email
    assert email().validate("a@b.com").valid
    assert not email().validate("invalid").valid
    
    # Or
    v2 = min_val(10) | one_of([1, 2, 3])
    assert v2.validate(15).valid
    assert v2.validate(2).valid
    assert not v2.validate(5).valid
    
    # Schema
    user_schema = schema({
        "name": required() & min_length(2),
        "email": required() & email(),
        "age": required() & min_val(0) & max_val(150),
    })
    
    r = user_schema.validate({"name": "Alice", "email": "alice@test.com", "age": 30})
    assert r.valid
    
    r = user_schema.validate({"name": "A", "email": "bad", "age": -1})
    assert not r.valid
    assert len(r.errors) == 3
    
    print("All tests passed!")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        test()
    else:
        print("Usage: validator2.py test")
