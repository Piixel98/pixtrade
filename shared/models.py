from enum import Enum


class Environment(str, Enum):
    LOCAL = "local"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"

class SecurityFrameOptions(str, Enum):
    SAMEORIGIN = "SAMEORIGIN"
    DENY = "DENY"
    ALLOW_FROM = "ALLOW-FROM"