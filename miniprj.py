from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime

app = FastAPI()

tasks_db = [
    {
        "id": 1, 
        "title": "Thiet ke database Shop AI", 
        "description": "Xay dung bang va toi uu index", 
        "assignee": "QuyDev", 
        "priority": 1, 
        "status": "todo",
        "created_at": "2026-07-01T09:00:00Z"
    },
    {
        "id": 2, 
        "title": "Code bo API Authen", 
        "description": "Trien khai filter verify JWT token", 
        "assignee": "FixerQ", 
        "priority": 2, 
        "status": "done",
        "created_at": "2026-07-01T10:00:00Z"
    }
]

class TaskCreateSchema(BaseModel):
    title: str = Field(..., min_length=3, max_length=100)
    description: str = Field(..., min_length=1)
    assignee: str = Field(..., min_length=1)
    priority: int = Field(..., ge=1, le=5)

class TaskStatusUpdateSchema(BaseModel):
    status: str = Field(..., min_length=1)

def get_current_iso_time() -> str:
    return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

def make_unified_response(status_code: int, message: str, data: Any = None, error: Optional[str] = None, path: str = "") -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "statusCode": status_code,
            "message": message,
            "data": data,
            "error": error,
            "timestamp": get_current_iso_time(),
            "path": path
        }
    )

def calculate_team_metrics() -> tuple[int, int, float]:
    total_tasks = len(tasks_db)
    if total_tasks == 0:
        return (0, 0, 0.0)
    completed_tasks = sum(1 for t in tasks_db if t["status"] == "done")
    completion_rate = round((completed_tasks / total_tasks) * 100, 1)
    return (total_tasks, completed_tasks, completion_rate)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return make_unified_response(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        message="Lỗi: Dữ liệu đầu vào không hợp lệ hoặc sai định dạng quy định!",
        error="ERR-VAL-422: Validation error at Request Body fields constraint layout.",
        path=request.url.path
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return make_unified_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        message="Lỗi hệ thống nội bộ!",
        error=f"ERR-SYS-500: {str(exc)}",
        path=request.url.path
    )

@app.get("/tasks")
def get_all_tasks(request: Request, status: Optional[str] = None):
    if status:
        filtered_tasks = [t for t in tasks_db if t["status"] == status]
    else:
        filtered_tasks = tasks_db
    return make_unified_response(
        status_code=status.HTTP_200_OK,
        message="Lấy danh sách công việc thành công!",
        data=filtered_tasks,
        path=request.url.path
    )

@app.post("/tasks")
def create_task(request: Request, task_in: TaskCreateSchema):
    for t in tasks_db:
        if t["title"] == task_in.title:
            return make_unified_response(
                status_code=status.HTTP_400_BAD_REQUEST,
                message="Lỗi: Tiêu đề công việc này đã tồn tại trong nhóm!",
                error="ERR-TASK-01: Task conflict: Title field duplicates an existing record.",
                path=request.url.path
            )
    
    max_id = max([t["id"] for t in tasks_db]) if tasks_db else 0
    new_task = {
        "id": max_id + 1,
        "title": task_in.title,
        "description": task_in.description,
        "assignee": task_in.assignee,
        "priority": task_in.priority,
        "status": "todo",
        "created_at": get_current_iso_time()
    }
    tasks_db.append(new_task)
    return make_unified_response(
        status_code=status.HTTP_201_CREATED,
        message="Khởi tạo công việc mới thành công!",
        data=new_task,
        path=request.url.path
    )

@app.put("/tasks/{task_id}")
def update_task_status(request: Request, task_id: int, status_in: TaskStatusUpdateSchema):
    target_task = None
    for t in tasks_db:
        if t["id"] == task_id:
            target_task = t
            break
            
    if not target_task:
        return make_unified_response(
            status_code=status.HTTP_404_NOT_FOUND,
            message="Lỗi: Không tìm thấy công việc tương ứng với ID cung cấp!",
            error="ERR-TASK-03: Task not found.",
            path=request.url.path
        )
        
    if target_task["status"] == "done":
        return make_unified_response(
            status_code=status.HTTP_400_BAD_REQUEST,
            message="Lỗi: Công việc đã hoàn thành, không thể thay đổi trạng thái!",
            error="ERR-TASK-04: Cannot update status for a completed task.",
            path=request.url.path
        )
        
    target_task["status"] = status_in.status
    return make_unified_response(
        status_code=status.HTTP_200_OK,
        message="Cập nhật tiến độ công việc thành công!",
        data=target_task,
        path=request.url.path
    )

@app.get("/tasks/analytics/dashboard")
def get_dashboard_analytics(request: Request):
    total, completed, rate = calculate_team_metrics()
    data = {
        "total_tasks": total,
        "completed_tasks": completed,
        "completion_rate_percentage": rate
    }
    return make_unified_response(
        status_code=status.HTTP_200_OK,
        message="Lấy số liệu thống kê hiệu suất nhóm thành công!",
        data=data,
        path=request.url.path
    )