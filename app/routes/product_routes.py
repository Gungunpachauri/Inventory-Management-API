from fastapi import APIRouter, Depends
from app.database import product_collection
from app.schemas.product_schema import Product
from app.utils.auth_handler import get_current_user, require_supplier, require_admin
from app.utils.validators import validate_object_id
from bson import ObjectId
from typing import Literal
from app.utils.audit_logger import audit_log

router = APIRouter()

@router.post("/products")
@audit_log(action="CREATE_PRODUCT")
async def create_product(
    product: Product, 
    current_user: dict = Depends(require_supplier)
):
    """Create a new product. Supplier role required."""
    result = await product_collection.insert_one(product.dict())
    return {
        "message": "Product created successfully",
        "id": str(result.inserted_id)
    }

@router.get("/products")
async def get_products(current_user: dict = Depends(get_current_user)):
    """Get all products. Any authenticated user."""
    products = []

    async for product in product_collection.find():
        product["_id"] = str(product["_id"])
        products.append(product)

    return {"products": products, "count": len(products)}

@router.put("/products/{id}")
@audit_log(action="UPDATE_PRODUCT")
async def update_product(
    id: str, 
    product: Product, 
    current_user: dict = Depends(require_supplier)
):
    """Update a product. Supplier role required."""
    # Validate product_id format
    validated_id = validate_object_id(id)
    
    result = await product_collection.update_one(
        {"_id": validated_id},
        {"$set": product.dict()}
    )
    
    if result.matched_count == 0:
        return {"message": "Product not found"}
    
    return {
        "message": "Product updated successfully",
        "id": id,
        "modified": result.modified_count > 0
    }

@router.delete("/products/{id}")
@audit_log(action="DELETE_PRODUCT")
async def delete_product(
    id: str, 
    current_user: dict = Depends(require_admin)
):
    """Delete a product. Admin role required."""
    # Validate product_id format
    validated_id = validate_object_id(id)
    
    result = await product_collection.delete_one({"_id": validated_id})
    
    if result.deleted_count == 0:
        return {"message": "Product not found"}
    
    return {
        "message": "Product deleted successfully",
        "id": id
    }
