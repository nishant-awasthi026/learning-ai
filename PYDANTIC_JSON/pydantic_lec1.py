from pydantic import BaseModel,Field
from typing import Dict, List, Optional

class ResearchStudent(BaseModel):
    user_id: int
    user_name: str
    paper_written: List[str]
    edu: Dict[str,str]
    user_dp: Optional[str] = None #None is default

# TODO: Create Employee model
# Fields:
# - id: int
# - name: str (min 3 chars)
# - department: optional str (default 'General')
# - salary: float (must be >= 10000)

class Employee(BaseModel):
    id: int
    name: str = Field(
        ...,
        min_length=3,
        max_length=50,
        description="Researchers Name",
        examples="Nishant Awasthi"
    )
    department: Optional[str]="General"
    salary: float = Field(
        ...,
        gt=10000
    )

# Input
emp = Employee(
    id=101,
    name="Nishant Awasthi",
    department="Engineering",
    salary=50000
)

# Print output
print(emp)
print(emp.model_dump())
#model_dump() means to convert into JSON