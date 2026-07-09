from pydantic import BaseModel
from typing import Optional

class FindingUpdate(BaseModel):
    status: Optional[str] = None
    cwe_id: Optional[str] = None
    owasp_category: Optional[str] = None