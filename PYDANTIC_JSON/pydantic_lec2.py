# model behavior
"""
These are three decorators provided by Pydantic:

1. field_validator:
   Validates or transforms the value of one or more individual fields.
   Runs during field validation. Supports 'before' and 'after' modes.

2. model_validator:
   Validates or transforms the entire model, allowing you to access
   multiple fields together. Supports 'before', 'after', and 'wrap' modes.

3. computed_field:
   Includes a computed property in the model's serialization output.
   Usually used with @property to derive a value from existing fields.
   It does not perform validation or store the computed value separately.

   
field_validator -> Validate one field.
model_validator -> Validate relationships between multiple fields or the entire model.
computed_field -> Calculate a value and include it in the model output.
"""

from pydantic import BaseModel, field_validator, model_validator, computed_field,Field

class Employee(BaseModel):
    name: str
    age: int
    salary: int

    # 1. Validate a single field
    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        return value.strip().title()

    # 2. Validate the entire model
    @model_validator(mode="after")
    def validate_age(self):
        if self.age < 18:
            raise ValueError("18 Saal Ho Kr Aana Next Time")
        return self
    
    # 3. Calculate a field automatically
    @computed_field
    @property
    def annual_salary(self) -> int:
        return self.salary * 12


emp = Employee(name=" nishant ", age=22, salary=30000)

print(emp.name)           # Nishant
print(emp.annual_salary)  # 360000




"""
# TODO: Create Booking model
# Fields:
# - user id: int
# - room_id: int
# - nights: int (must be >=1)
# - rate_per_night: float
# Also, add computed field: total_amount = nights * rate_per_night
"""

class booking(BaseModel):
    user_id: int
    room_id: int
    nights: int #= Field(..., ge=1)
    rate_per_night: float

    @field_validator("nights")
    @classmethod
    def validate_nights_mustBeGreaterThanAndEqualsToOne(cls, val):
        if val < 1:
            raise ValueError("This is my Error of Nights")
        else:
            return val

    @computed_field
    @property
    def total_amount(self) -> float:
        return self.nights * self.rate_per_night

book = booking(user_id=1126, room_id=310, nights=1, rate_per_night=5.1)
print(book.model_dump_json())