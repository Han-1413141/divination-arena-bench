"""Check each signed decision against the bound review plan."""
from exam import Panel
from study_resources.field_protocol_v1 import signed

if __name__ == "__main__":
    signed.main(Panel)
