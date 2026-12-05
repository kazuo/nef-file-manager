"""What a run did, and the summary block printed at the end (OUT)."""
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import List


# Width of the summary's label column: the longest label plus one space
SUMMARY_LABEL_WIDTH = len("File groups processed: ")


@dataclass
class OrganizeResult:
    """What a run did. `complete` is False if any supported file was left behind."""
    refused: bool = False
    total_groups: int = 0
    files_transferred: int = 0
    files_already_present: int = 0
    files_failed: List[Path] = field(default_factory=list)
    groups_no_metadata: List[Path] = field(default_factory=list)  # primary file of each group
    groups_no_date: List[Path] = field(default_factory=list)      # primary file of each group
    files_not_imported: int = 0
    folders_created: int = 0
    groups_renamed: int = 0
    unsupported_groups: int = 0
    start_time: float = field(default_factory=time.time)
    indexing_time: float = 0
    metadata_time: float = 0
    transfer_time: float = 0

    @property
    def complete(self) -> bool:
        return not self.refused and self.files_not_imported == 0

    def print_summary(self, copy_only: bool):
        total_time = time.time() - self.start_time
        action = "Copied" if copy_only else "Moved"
        status = "complete" if self.complete else f"INCOMPLETE ({self.files_not_imported} file(s) not imported)"

        print("\n" + "="*40)
        print("ORGANIZATION SUMMARY")
        print("="*40)

        def line(label: str, value: str) -> None:
            print(f"{label:<{SUMMARY_LABEL_WIDTH}}{value}")  # values line up in one column

        line("File groups processed:", f"{self.total_groups}")
        line(f"Files {action.lower()}:", f"{self.files_transferred}")
        line("Files already present:", f"{self.files_already_present}")
        line("Files failed:", f"{len(self.files_failed)}")
        line("Groups no metadata:", f"{len(self.groups_no_metadata)}")
        line("Groups no date:", f"{len(self.groups_no_date)}")
        line("Folders created:", f"{self.folders_created}")
        line("Groups renamed:", f"{self.groups_renamed}")
        line("Unsupported groups:", f"{self.unsupported_groups}")
        print("-"*40)
        line("Indexing phase:", f"{self.indexing_time:.2f}s")
        line("Metadata phase:", f"{self.metadata_time:.2f}s")
        line("Transfer phase:", f"{self.transfer_time:.2f}s")
        line("Total time elapsed:", f"{total_time:.2f}s")
        print("-"*40)
        line("Result:", f"{status}")
        print("="*40)
