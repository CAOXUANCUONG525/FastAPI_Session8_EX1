from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from datetime import date

app = FastAPI()

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]

class CarrierInput(BaseModel):
    code: str
    name: str
    max_weight_capacity: int
    status: str

class ShipmentInput(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int
    dispatch_date: date
    shift: str

@app.get("/carriers")
def get_carriers(keyword: str = None, status: str = None, min_weight: int = None):
    results = carriers
    if keyword:
        results = [c for c in results if keyword.lower() in c["name"].lower() or keyword.lower() in c["code"].lower()]
    if status:
        results = [c for c in results if c["status"] == status]
    if min_weight:
        results = [c for c in results if c["max_weight_capacity"] >= min_weight]
    return results

@app.get("/carriers/{carrier_id}")
def get_carrier(carrier_id: int):
    for c in carriers:
        if c["id"] == carrier_id:
            return c
    raise HTTPException(status_code=404, detail="Carrier not found")

@app.post("/carriers")
def create_carrier(data: CarrierInput):
    # Kiểm tra trùng code
    for c in carriers:
        if c["code"].upper() == data.code.upper():
            raise HTTPException(status_code=400, detail="Mã code đã tồn tại")
            
    # Kiểm tra validate cơ bản
    if not data.name.strip() or len(data.name) < 3:
        raise HTTPException(status_code=400, detail="Tên không được rỗng và phải từ 3 ký tự trở lên")
    if data.max_weight_capacity <= 0:
        raise HTTPException(status_code=400, detail="Tải trọng phải lớn hơn 0")
    if data.status not in ["ACTIVE", "INACTIVE", "SUSPENDED"]:
        raise HTTPException(status_code=400, detail="Trạng thái không hợp lệ")

    new_id = max([c["id"] for c in carriers]) + 1 if carriers else 1
    new_carrier = {"id": new_id, **data.model_dump()}
    carriers.append(new_carrier)
    return new_carrier

# 4. Cập nhật
@app.put("/carriers/{carrier_id}")
def update_carrier(carrier_id: int, data: CarrierInput):
    for c in carriers:
        if c["id"] == carrier_id:
            c.update(data.model_dump())
            return c
    raise HTTPException(status_code=404, detail="Carrier not found")

# 5. Xóa
@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    for i, c in enumerate(carriers):
        if c["id"] == carrier_id:
            carriers.pop(i)
            return {"message": "Xóa thành công"}
    raise HTTPException(status_code=404, detail="Carrier not found")


#  Xem danh sách chuyến hàng
@app.get("/shipments")
def get_shipments():
    return shipments

# Tạo chuyến hàng mới (Kèm 5 điều kiện kiểm tra)
@app.post("/shipments")
def create_shipment(data: ShipmentInput):
    # Điều kiện 1: Tìm đối tác xem có tồn tại không
    partner = None
    for c in carriers:
        if c["id"] == data.carrier_id:
            partner = c
            break
    if not partner:
        raise HTTPException(status_code=400, detail="Đối tác không tồn tại")

    # Điều kiện 2: Phải có trạng thái ACTIVE
    if partner["status"] != "ACTIVE":
        raise HTTPException(status_code=400, detail="Đối tác đang bị đình chỉ hoặc bảo trì")

    # Điều kiện 3: Khối lượng phải > 0
    if data.total_weight <= 0:
        raise HTTPException(status_code=400, detail="Khối lượng phải lớn hơn 0")

    # Điều kiện 4: Khối lượng không vượt quá tải trọng xe
    if data.total_weight > partner["max_weight_capacity"]:
        raise HTTPException(status_code=400, detail="Vượt quá tải trọng tối đa của đối tác")

    # Điều kiện 5: Không trùng lịch (cùng ngày, cùng ca)
    for s in shipments:
        # Chuyển data.dispatch_date thành chuỗi YYYY-MM-DD để so sánh với dữ liệu mẫu
        if (s["carrier_id"] == data.carrier_id and 
            str(s["dispatch_date"]) == str(data.dispatch_date) and 
            s["shift"] == data.shift):
            raise HTTPException(status_code=400, detail="Đối tác này đã có lịch chạy vào ca này trong ngày")

    # Nếu vượt qua hết các bước check -> Lưu chuyến hàng
    new_id = max([s["id"] for s in shipments]) + 1 if shipments else 1
    new_shipment = {
        "id": new_id,
        "carrier_id": data.carrier_id,
        "order_reference": data.order_reference,
        "total_weight": data.total_weight,
        "dispatch_date": str(data.dispatch_date), # Lưu dạng chuỗi cho đồng bộ
        "shift": data.shift
    }
    shipments.append(new_shipment)
    return new_shipment