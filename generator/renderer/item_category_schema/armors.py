from ..item_schema_common import (
    FieldExtractor,
    context_field,
    field,
    required_skill_value,
    tier,
)

FIELDS: dict[str, FieldExtractor] = {
    "Icon": context_field("icon"),
    "Name": field("Name"),
    "Tier": tier("Tier"),
    "Armor Slot": field(
        "ArmorSlot",
        transform=lambda value: (
            value.rsplit("::", 1)[-1] if isinstance(value, str) else ""
        ),
    ),
    "Armor": field("Armor"),
    "Movement Speed Reduction": field("MovementSpeedReduction"),
    "Skill Requirements": field(
        "SkillRequirements",
        transform=required_skill_value,
    ),
}
