from typing import Annotated
from fastapi import Form, HTTPException
from datetime import UTC, datetime
from longlink import Context, APIRouter
from sqlmodel import col, select
from collections.abc import Sequence
from src.models.contacts import Contact
from src.schemas.contacts import ContactRead, ContactWrite

router = APIRouter(prefix="/api/contacts")


@router.get("", response_model=list[ContactRead])
async def contacts_get_endpoint(ctx: Context) -> Sequence[Contact]:
    """List active and archived contacts without losing their history."""

    result = await ctx.database.exec(
        select(Contact).order_by(col(Contact.name), col(Contact.id))
    )
    contacts = result.all()
    return contacts


@router.post("", response_model=ContactRead, status_code=201)
async def contact_post_endpoint(
    data: Annotated[ContactWrite, Form()], ctx: Context
) -> Contact:
    """Create a customer or supplier with optional billing details."""

    contact = Contact(
        name=data.name,
        role=data.role,
        email=data.email,
        tax_id=data.tax_id,
        billing_address=data.billing_address,
    )
    ctx.database.add(contact)
    await ctx.database.commit()
    return contact


@router.put("/{contact_id}", response_model=ContactRead)
async def contact_put_endpoint(
    contact_id: int, data: Annotated[ContactWrite, Form()], ctx: Context
) -> Contact:
    """Replace editable details while preserving archive state and attribution."""

    contact = await ctx.database.get(Contact, contact_id)
    if contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")
    contact.sqlmodel_update(data.model_dump())
    await ctx.database.commit()
    return contact


@router.post("/{contact_id}/archive", response_model=ContactRead)
async def contact_archive_endpoint(contact_id: int, ctx: Context) -> Contact:
    """Archive a contact without deleting its details."""

    contact = await ctx.database.get(Contact, contact_id)
    if contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")
    if contact.archived_at is None:
        contact.archived_at = datetime.now(UTC)
    await ctx.database.commit()
    return contact


@router.post("/{contact_id}/restore", response_model=ContactRead)
async def contact_restore_endpoint(contact_id: int, ctx: Context) -> Contact:
    """Restore an archived contact to the active address book."""

    contact = await ctx.database.get(Contact, contact_id)
    if contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")
    contact.archived_at = None
    await ctx.database.commit()
    return contact
