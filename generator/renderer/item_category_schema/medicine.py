from ..item_schema_common import (
    FieldExtractor,
    context_field,
    field,
    healing_status_effect_field,
    tier,
)

FIELDS: dict[str, FieldExtractor] = {
    "Icon": context_field("icon"),
    "Name": field("Name"),
    "Tier": tier("Tier"),
    "Healing Value": healing_status_effect_field("StatusEffects", "HealingValue"),
    "Healing Duration": healing_status_effect_field("StatusEffects", "Duration"),
    "Healing Interval": healing_status_effect_field("StatusEffects", "Interval"),
    "Healing Cancelled by Damage": healing_status_effect_field(
        "StatusEffects", "bIsCancelledByDamage"
    ),
    "Damage Cancellation Threshold": healing_status_effect_field(
        "StatusEffects", "CancelDamageThreshold"
    ),
}
