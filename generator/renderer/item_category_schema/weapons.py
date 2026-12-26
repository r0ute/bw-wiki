from ..item_schema_common import (
    FieldExtractor,
    asset_reference_name,
    context_field,
    field,
    required_skill_value,
    tier,
)

FIELDS: dict[str, FieldExtractor] = {
    "Icon": context_field("icon"),
    "Name": field("Name"),
    "Tier": tier("Tier"),
    "Damage Type": field("DamageType", transform=asset_reference_name),
    "Damage": field("Damage"),
    "Skill Requirements": field(
        "SkillRequirements",
        transform=required_skill_value,
    ),
    "Weapon Speed": field("WeaponSpeed"),
    "Weapon Length": field("WeaponLength"),
}
