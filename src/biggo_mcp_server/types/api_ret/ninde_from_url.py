from pydantic import BaseModel, Field

"""
Example (old shape, still accepted):

{
"biggo": [
    {
    "id": "tw_pec_momoshop",
    "region": "tw"
    }
],
"honey": []
}

Current API shape (verified 2026-12-03):
{"result": true, "nindex": "tw_pec_momoshop", "region": "tw"}

The old shape made .nindex always None on the new API, so
price_history_with_url always answered "No price history found" even
for URLs that do have history (price_history_with_history_id works
for the same product).
"""


class NindexFromUrlItem(BaseModel):
    id: str
    region: str


class NindexFromUrlAPIRet(BaseModel):
    biggo: list[NindexFromUrlItem] = Field(default_factory=list)
    # New API shape fields.
    result: bool = False
    nindex: str | None = None
    region: str | None = None

    @property
    def resolved_nindex(self) -> str | None:
        if self.nindex:
            return self.nindex
        if len(self.biggo) == 0:
            return None
        return self.biggo[0].id
