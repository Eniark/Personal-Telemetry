from enum import Enum


class EventCategory(Enum):
    STUDYING = ("studying", "#22C55E")
    GAMING = ("gaming", "#818CF8")
    SOCIAL_MEDIA = ("social_media", "#F59E0B")
    ENTERTAINMENT = ("entertainment", "#EC4899")
    OTHER = ("other", "#64748B")

    def __new__(cls, value: str, color: str):
        obj = object.__new__(cls)
        obj._value_ = value
        obj.color = color
        return obj

    @classmethod
    def get_color(cls, value: str, default: str = "#94A3B8") -> str:
        try:
            return cls(value).color
        except ValueError:
            return default


class ClassificationRole(Enum):
    USER = 'user'
    AI = 'ai'


class SlidingStrategy(Enum):
    IN = 'IN'
    OUT = 'OUT'