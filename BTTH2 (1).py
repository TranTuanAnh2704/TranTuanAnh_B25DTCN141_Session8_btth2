from fastapi import FastAPI, HTTPException, status, Request
from pydantic import BaseModel, Field
from datetime import date, datetime
from typing import Optional, Any
import re

app = FastAPI(title="IT Asset Management API")

class CreateAsset(BaseModel):
    serial_number: str
    model: str = Field(..., min_length=2, max_length=255)
    stock_available: int = Field(..., ge=0)
    status: str

class UpdateAsset(BaseModel):
    model: Optional[str] = Field(None, min_length=2, max_length=255)
    stock_available: Optional[int] = Field(None, ge=0)
    status: Optional[str] = None

class CreateAllocation(BaseModel):
    asset_id: int
    employee_email: str 
    allocated_quantity: int = Field(..., gt=0) 
    start_date: date
    duration_months: int = Field(..., ge=1, le=12) 

class BaseResponse(BaseModel):
    status_code: int
    message: str
    data: Optional[Any] = None
    error: Optional[str] = None
    time_stamp: str
    path: str

def create_response(request: Request, status_code: int, message: str, data=None, error=None):
    return BaseResponse(
        status_code=status_code,
        message=message,
        data=data,
        error=error,
        time_stamp=datetime.now().isoformat(),
        path=request.url.path
    )

assets = [
    {"id": 1, "serial_number": "SN-MAC-01", "model": "MacBook Pro M3", "stock_available": 5, "status": "READY"},
    {"id": 2, "serial_number": "SN-DELL-02", "model": "Dell UltraSharp 27", "stock_available": 10, "status": "READY"},
    {"id": 3, "serial_number": "SN-THINK-03", "model": "ThinkPad X1 Carbon", "stock_available": 0, "status": "REPAIRING"}
]

allocations = [
    {
        "id": 1,
        "asset_id": 1,
        "employee_email": "dev.nguyen@company.com",
        "allocated_quantity": 1,
        "start_date": date(2026, 7, 1),
        "duration_months": 12
    }
]

count_assets = 4
count_allocations = 2

EMAIL_REGEX = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"

@app.post("/assets", response_model=BaseResponse, status_code=status.HTTP_201_CREATED)
def create_asset(request: Request, new_asset: CreateAsset):
    global count_assets
    
    for asset in assets:
        if asset["serial_number"].upper() == new_asset.serial_number.upper():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Mã serial_number đã tồn tại trên hệ thống. Vui lòng kiểm tra lại!"
            )
            
    allowed_statuses = ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]
    if new_asset.status.upper() not in allowed_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Trạng thái không hợp lệ. Chỉ chấp nhận các giá trị: {', '.join(allowed_statuses)}"
        )

    asset_data = {
        "id": count_assets,
        "serial_number": new_asset.serial_number.upper(),
        "model": new_asset.model,
        "stock_available": new_asset.stock_available,
        "status": new_asset.status.upper()
    }
    assets.append(asset_data)
    count_assets += 1
    
    return create_response(
        request=request,
        status_code=status.HTTP_201_CREATED,
        message="Khai báo thiết bị mới thành công!",
        data=asset_data
    )


@app.get("/assets", response_model=BaseResponse)
def get_assets(
    request: Request,
    keyword: Optional[str] = None,
    status_asset: Optional[str] = None,
    min_stock: Optional[int] = None
):
    filter_assets = assets

    if keyword:
        kw = keyword.lower()
        filter_assets = [
            a for a in filter_assets if kw in a["model"].lower() or kw in a["serial_number"].lower()
        ]
    
    if status_asset:
        filter_assets = [
            a for a in filter_assets if status_asset.upper() == a["status"].upper()
        ]

    if min_stock is not None:
        filter_assets = [
            a for a in filter_assets if a["stock_available"] >= min_stock
        ]

    return create_response(
        request=request,
        status_code=status.HTTP_200_OK,
        message="Lấy danh mục tài sản thành công!",
        data=filter_assets
    )

@app.get("/assets/{asset_id}", response_model=BaseResponse)
def get_asset_by_id(request: Request, asset_id: int):
    for asset in assets:
        if asset["id"] == asset_id:
            return create_response(
                request=request,
                status_code=status.HTTP_200_OK,
                message="Lấy chi tiết thiết bị thành công!",
                data=asset
            )
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Asset not found"
    )

@app.put("/assets/{asset_id}", response_model=BaseResponse)
def update_asset(request: Request, asset_id: int, update_data: UpdateAsset):
    for asset in assets:
        if asset["id"] == asset_id:
            if update_data.model is not None:
                asset["model"] = update_data.model
            if update_data.stock_available is not None:
                asset["stock_available"] = update_data.stock_available
            if update_data.status is not None:
                allowed_statuses = ["READY", "ALLOCATED", "REPAIRING", "SCRAPPED"]
                if update_data.status.upper() not in allowed_statuses:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Trạng thái không hợp lệ. Chỉ chấp nhận: {', '.join(allowed_statuses)}"
                    )
                asset["status"] = update_data.status.upper()
                
            return create_response(
                request=request,
                status_code=status.HTTP_200_OK,
                message="Cập nhật cấu hình thông tin thiết bị thành công!",
                data=asset
            )
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Asset not found"
    )

@app.delete("/assets/{asset_id}", response_model=BaseResponse)
def delete_asset(request: Request, asset_id: int):
    for asset in assets:
        if asset["id"] == asset_id:
            assets.remove(asset)
            return create_response(
                request=request,
                status_code=status.HTTP_200_OK,
                message="Xóa thiết bị khỏi hệ thống thành công!",
                data=asset
            )
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Asset not found"
    )

@app.post("/allocations", response_model=BaseResponse, status_code=status.HTTP_201_CREATED)
def create_allocation(request: Request, new_alloc: CreateAllocation):
    global count_allocations, assets
    
    if not re.match(EMAIL_REGEX, new_alloc.employee_email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Định dạng email nhân sự không hợp lệ."
        )

    target_asset = None
    for asset in assets:
        if asset["id"] == new_alloc.asset_id:
            target_asset = asset
            break
            
    if not target_asset:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Thiết bị yêu cầu cấp phát không tồn tại trong danh mục công ty."
        )
        
    if target_asset["status"] != "READY":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Thiết bị đang không ở trạng thái sẵn sàng bàn giao (Trạng thái hiện tại: {target_asset['status']})."
        )
        
    if new_alloc.allocated_quantity > target_asset["stock_available"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Số lượng yêu cầu ({new_alloc.allocated_quantity}) vượt quá số lượng tồn kho khả dụng hiện tại ({target_asset['stock_available']})."
        )

    target_asset["stock_available"] -= new_alloc.allocated_quantity
    
    if target_asset["stock_available"] == 0:
        target_asset["status"] = "ALLOCATED"

    alloc_data = {
        "id": count_allocations,
        "asset_id": new_alloc.asset_id,
        "employee_email": new_alloc.employee_email,
        "allocated_quantity": new_alloc.allocated_quantity,
        "start_date": new_alloc.start_date,
        "duration_months": new_alloc.duration_months
    }
    allocations.append(alloc_data)
    count_allocations += 1
    
    return create_response(
        request=request,
        status_code=status.HTTP_201_CREATED,
        message="Đăng ký cấp phát thiết bị công nghệ thành công!",
        data=alloc_data
    )


@app.get("/allocations", response_model=BaseResponse)
def get_allocations(request: Request):
    return create_response(
        request=request,
        status_code=status.HTTP_200_OK,
        message="Lấy lịch sử danh sách cấp phát tài sản thành công!",
        data=allocations
    )