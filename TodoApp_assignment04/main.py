from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from typing import Optional, Dict
from datetime import datetime, date

app = FastAPI(title="In-Memory TODO API")

# -------------------------
# In-memory storage
# -------------------------
todos: Dict[int, "Todo"] = {}
current_id: int = 1


# -------------------------
# Pydantic Models
# -------------------------
class TodoBase(BaseModel):
    title: str = Field(..., max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    due_date: Optional[datetime] = None
    priority: int = Field(default=3, ge=1, le=5)
    completed: bool = False

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("title must not be empty")
        return v

    @field_validator("due_date")
    @classmethod
    def validate_due_date(cls, v: Optional[datetime]) -> Optional[datetime]:
        if v is not None and v.date() < date.today():
            raise ValueError("due_date must be today or in the future")
        return v


class TodoCreate(TodoBase):
    pass


class TodoUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    due_date: Optional[datetime] = None
    priority: Optional[int] = Field(None, ge=1, le=5)
    completed: Optional[bool] = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError("title must not be empty")
        return v

    @field_validator("due_date")
    @classmethod
    def validate_due_date(cls, v: Optional[datetime]) -> Optional[datetime]:
        if v is not None and v.date() < date.today():
            raise ValueError("due_date must be today or in the future")
        return v


class Todo(TodoBase):
    id: int


# -------------------------
# Global error handler
# -------------------------
@app.exception_handler(Exception)
async def internal_error_handler(request, exc):
    return HTTPException(
        status_code=500,
        detail="Internal server error"
    )


# -------------------------
# Routes
# -------------------------
@app.get("/")
def health_check():
    return {"status": "Health check:Good"}


@app.post("/todos", response_model=Todo, status_code=status.HTTP_201_CREATED)
def create_todo(todo: TodoCreate):
    global current_id

    new_todo = Todo(id=current_id, **todo.model_dump())
    todos[current_id] = new_todo
    current_id += 1

    return new_todo


@app.get("/todos", response_model=list[Todo])
def list_todos():
    return list(todos.values())


@app.get("/todos/{todo_id}", response_model=Todo)
def get_todo(todo_id: int):
    if todo_id not in todos:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todos[todo_id]


@app.put("/todos/{todo_id}", response_model=Todo)
def replace_todo(todo_id: int, todo: TodoCreate):
    if todo_id not in todos:
        raise HTTPException(status_code=404, detail="Todo not found")

    updated = Todo(id=todo_id, **todo.model_dump())
    todos[todo_id] = updated
    return updated


@app.patch("/todos/{todo_id}", response_model=Todo)
def update_todo(todo_id: int, todo: TodoUpdate):
    if todo_id not in todos:
        raise HTTPException(status_code=404, detail="Todo not found")

    stored = todos[todo_id]
    update_data = todo.model_dump(exclude_unset=True)

    updated = stored.model_copy(update=update_data)
    todos[todo_id] = updated
    return updated


@app.delete("/todos/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_todo(todo_id: int):
    if todo_id not in todos:
        raise HTTPException(status_code=404, detail="Todo not found")
    del todos[todo_id]


@app.patch("/todos/{todo_id}/toggle", response_model=Todo)
def toggle_todo(todo_id: int):
    if todo_id not in todos:
        raise HTTPException(status_code=404, detail="Todo not found")

    todo = todos[todo_id]
    todo.completed = not todo.completed
    todos[todo_id] = todo
    return todo
