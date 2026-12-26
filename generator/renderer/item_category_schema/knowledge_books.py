from ..item_schema_common import (
    FieldExtractor,
    context_field,
    enum_value,
    field,
    knowledge_status_effect_field,
)

FIELDS: dict[str, FieldExtractor] = {
    "Icon": context_field("icon"),
    "Name": field("Name"),
    "Minimum Skill Level": field("MinSkillLevel"),
    "Skill": knowledge_status_effect_field(
        "KnowledgeItemStatusEffect", "Skill", transform=enum_value
    ),
    "Skill Experience": knowledge_status_effect_field(
        "KnowledgeItemStatusEffect", "SkillExpToGain"
    ),
}
