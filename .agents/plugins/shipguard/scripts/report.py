"""Write SHIPGUARD_REPORT.md for judges and teammates."""
import os, sys, time
import audit, core


def build(root="."):
    parts = [
        "# ShipGuard report",
        time.strftime("Generated %Y-%m-%d %H:%M"),
        "## Readiness",
        "```\n" + core.ship_check(root) + "\n```",
        "## Secret scan",
        "```\n" + core.scan(root) + "\n```",
        "## Gated actions",
        audit.summary(root),
        "## Import graph",
        "```mermaid\n" + core.graph(root) + "\n```",
    ]
    return "\n\n".join(parts) + "\n"


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    with open(os.path.join(root, "SHIPGUARD_REPORT.md"), "w", encoding="utf-8") as f:
        f.write(build(root))
    print("Wrote SHIPGUARD_REPORT.md")
