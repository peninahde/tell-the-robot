"""The same rule for both models: the program is the first line of the reply."""


def program_line(reply: str) -> str:
    """The first line that is neither blank nor a code fence, or "" if there is none."""
    for line in reply.splitlines():
        if line.strip() and not line.strip().startswith("```"):
            return line.strip()
    return ""


def is_complete(reply: str) -> bool:
    """True once the program line has ended, so generation can stop."""
    return bool(program_line(reply[:reply.rfind("\n") + 1]))
