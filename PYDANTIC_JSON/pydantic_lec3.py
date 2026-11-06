#nested models & self nested model
"""
USERS
    ->USER_ID
    ->NAME
    ->ADDRESS
        ->STREET NAME
        ->STATE
        ->PIN CODE
    ->COMMENTS[]
        ->COM_ID
        ->COM_TXT
        ->REPLY[]
            ->COM_ID
            ->COM_TXT
            ->REPLY[]
                ->...
"""
from pydantic import BaseModel, Field
from typing import List,Optional

class Address(BaseModel):
    street_name: str
    state: str
    pin_code: int = Field(
        ...,
        ge=100000,
        le=999999
    )

class Comments(BaseModel):
    com_id:int
    com_txt:str
    replies: Optional[List['Comments']]=None
#this is forward refrencing so we have to rebuild it
Comments.model_rebuild()

class Users(BaseModel):
    user_id:int
    name:str
    address: Address
    comments: Optional[List['Comments']] = None
Comments.model_rebuild()

input =  {
    "user_id": 101,
    "name": "Nishant Awasthi",

    "address": {
        "street_name": "Sector 62",
        "state": "Uttar Pradesh",
        "pin_code": "201301"
    },

    "comments": [
        {
            "com_id": 1,
            "com_txt": "This is my original comment",

            "replies": [
                {
                    "com_id": 2,
                    "com_txt": "First reply",
                    "replies": []
                },
                {
                    "com_id": 3,
                    "com_txt": "Second reply",
                    "replies": [
                        {
                            "com_id": 5,
                            "com_txt": "Nested reply 1",
                            "replies": []
                        },
                        {
                            "com_id": 6,
                            "com_txt": "Nested reply 2",
                            "replies": []
                        },
                        {
                            "com_id": 7,
                            "com_txt": "Nested reply 3",
                            "replies": []
                        }
                    ]
                },
                {
                    "com_id": 4,
                    "com_txt": "Third reply",
                    "replies": []
                },
                {
                    "com_id": 8,
                    "com_txt": "Fourth reply",
                    "replies": []
                }
            ]
        }
    ]
}

#print(Users(**input).model_dump_json(indent=4))


# TODO: Create Course model
# Each Course has modules
# Each Module has lessons

from typing import Optional
from pydantic import BaseModel

class Lesson(BaseModel):
    lesson_number: int
    lesson_title: str
    lesson_url: str

class Module(BaseModel):
    module_number: int
    module_title: str
    lessons: Optional[list[Lesson]] = None

class Course(BaseModel):
    course_id: str
    course_name: str
    modules: Optional[list[Module]] = None

input2 = {
    "course_id": "21AB#DS",
    "course_name": "COMPUTER-SCIENCE",
    "modules": [
        {
            "module_number": 1,
            "module_title": "OOPS",
            "lessons": [
                {
                    "lesson_number": 1,
                    "lesson_title": "Introduction to OOPS",
                    "lesson_url": "https://example.com/oops-intro"
                },
                {
                    "lesson_number": 2,
                    "lesson_title": "Classes and Objects",
                    "lesson_url": "https://example.com/classes"
                },
                {
                    "lesson_number": 3,
                    "lesson_title": "Inheritance",
                    "lesson_url": "https://example.com/inheritance"
                }
            ]
        },
        {
            "module_number": 2,
            "module_title": "DATA STRUCTURES",
            "lessons": [
                {
                    "lesson_number": 1,
                    "lesson_title": "Arrays",
                    "lesson_url": "https://example.com/arrays"
                },
                {
                    "lesson_number": 2,
                    "lesson_title": "Linked Lists",
                    "lesson_url": "https://example.com/linked-lists"
                }
            ]
        }
    ]
}

print(Course(**input2).model_dump_json(indent=4))