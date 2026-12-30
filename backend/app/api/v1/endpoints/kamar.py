from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.schemas.kamar import RoomCreate, RoomUpdate, RoomResponse
from app.api.v1.endpoints.deps import get_pemilik_saja, get_validasi_user
from app.core.database import get_db
from app.services import kamar as kamar_service

router = APIRouter()

@router.post("", response_model=RoomResponse, status_code=status.HTTP_201_CREATED)
def tambah_kamar(
    kamar_in: RoomCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_pemilik_saja)
):
    return kamar_service.create_kamar(db, kamar_in)

@router.get("", response_model=List[RoomResponse])
def ambil_semua_kamar(
    skip: int = Query(default=0, ge=0),
    limit: Optional[int] = Query(default=None, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user = Depends(get_validasi_user)
):
    return kamar_service.get_all_kamar(db, skip, limit)

@router.put("/{kamar_id}", response_model=RoomResponse)
def ubah_data_kamar(
    kamar_id: int,
    kamar_in: RoomUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(get_pemilik_saja)
):
    return kamar_service.update_kamar(db, kamar_id, kamar_in)

@router.delete("/{kamar_id}", status_code=status.HTTP_204_NO_CONTENT)
def hapus_kamar(
    kamar_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_pemilik_saja) # Proteksi RBAC: Hanya Pemilik
):
    kamar_service.delete_kamar(db, kamar_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
