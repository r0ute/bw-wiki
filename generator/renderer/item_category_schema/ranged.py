from ..item_schema_common import (
    FieldExtractor,
    asset_reference_name,
    context_field,
    field,
    nonzero_value,
    required_skill_value,
    tier,
)

FIELDS: dict[str, FieldExtractor] = {
    "Icon": context_field("icon"),
    "Name": field("Name"),
    "Tier": tier("Tier"),
    "Damage Type": field("DamageType", transform=asset_reference_name),
    "Draw Weight (lbs)": field("DrawWeightLbs", transform=nonzero_value),
    "Projectile Speed": field("ProjectileSpeed", transform=nonzero_value),
    "Speed Reduction": field("SpeedReduction", transform=nonzero_value),
    "Skill Requirements": field(
        "SkillRequirements",
        transform=required_skill_value,
    ),
}
