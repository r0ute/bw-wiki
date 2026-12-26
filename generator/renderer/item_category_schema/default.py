from ..item_schema_common import (
    FieldExtractor,
    context_field,
    field,
    tier,
)

FIELDS: dict[str, FieldExtractor] = {
    "Icon": context_field("icon"),
    "Name": field("Name"),
    "Tier": tier("Tier"),
    "Description": field("Description"),
    "Acquisition Hint": field("AcquisitionHint"),
}
