"""
Fixed Reports Router
- GET /api/reports/{id}/download?format=csv|xlsx|json|pdf
- GET /api/reports/generate?type=...&format=csv  (GET for direct browser download)
- POST /api/reports/generate  (JSON response)
- GET  /api/reports/  (list)
"""
import io
import re
import csv as csv_module
import json
from datetime import datetime
from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import StreamingResponse, JSONResponse
from sqlalchemy.orm import Session
from database import get_db
import models, auth
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/api/reports", tags=["reports"])

class ReportRequest(BaseModel):
    report_type: str
    department: Optional[str] = None
    date_range: Optional[str] = None
    limit: Optional[int] = None
    output_format: str = "json"

# ─── Helper: convert markdown table to CSV rows ────────────────────────────────
def markdown_to_csv(content: str) -> str:
    """Convert ALL markdown tables in content to clean RFC-4180 CSV.
    Keeps ₹ symbol, uses quoting for fields with commas/special chars."""
    lines = content.split("\n")
    all_rows = []
    in_table = False

    for line in lines:
        stripped = line.strip()
        if not stripped.startswith("|"):
            if in_table and all_rows:
                # blank line between tables — keep a separator row
                all_rows.append([])
            in_table = False
            continue
        # Skip separator rows (|---|---|)
        if re.match(r'^\|[\s\-|:]+\|$', stripped):
            in_table = True
            continue
        in_table = True
        # Split by pipe, strip whitespace and ** formatting
        cells = [c.strip().replace("**", "").strip() for c in stripped.split("|") if c.strip() != ""]
        if cells:
            all_rows.append(cells)

    if not all_rows:
        # Fallback: return raw text as single-column CSV
        return "\n".join(f'"{line.strip()}"' for line in content.split("\n") if line.strip())

    buf = io.StringIO()
    w = csv_module.writer(buf, quoting=csv_module.QUOTE_MINIMAL, lineterminator="\r\n")
    for row in all_rows:
        if row:  # skip blank separator rows
            w.writerow(row)

    return buf.getvalue()


def data_to_csv(data: list, headers: list = None) -> str:
    """Convert list of dicts/tuples to CSV."""
    if not data:
        return ""
    
    buf = io.StringIO()
    
    # Auto-detect headers if not provided
    if headers is None and isinstance(data[0], dict):
        headers = list(data[0].keys())
    elif headers is None and isinstance(data[0], (list, tuple)):
        headers = [f"Column {i+1}" for i in range(len(data[0]))]
    
    w = csv_module.writer(buf, quoting=csv_module.QUOTE_MINIMAL, lineterminator='\n')
    
    # Write headers
    if headers:
        w.writerow(headers)
    
    # Write data
    for row in data:
        if isinstance(row, dict):
            w.writerow([str(row.get(h, "")) for h in headers])
        else:
            w.writerow([str(v) for v in row])
    
    return buf.getvalue()

def content_to_xlsx(content: str, report_type: str) -> bytes:
    """Convert markdown table to professional Excel bytes with numeric types"""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Report Data"
        
        tables = [t for t in content.split("\n\n") if "|" in t and "-" in t]
        if not tables: return b""
        table = max(tables, key=lambda t: t.count("\n"))
        lines = [l.strip() for l in table.split("\n") if l.strip().startswith("|")]
        
        # Styles
        hdr_font = Font(bold=True, color="FFFFFF")
        hdr_fill = PatternFill("solid", fgColor="1F4E78") # Dark Blue
        align = Alignment(horizontal="center", vertical="center")
        
        r_idx = 1
        for line in lines:
            if "---" in line: continue
            cells = [c.strip().replace("**", "").replace("₹", "").replace(",", "").strip() for c in line.split("|") if c.strip()]
            if not cells: continue
            
            for c_idx, val in enumerate(cells, 1):
                # Try to convert to numbers for Excel features (sum, etc)
                clean_val = val
                try:
                    if "." in val or val.isdigit():
                        clean_val = float(val) if "." in val else int(val)
                except: pass
                
                cell = ws.cell(row=r_idx, column=c_idx, value=clean_val)
                if r_idx == 1:
                    cell.font = hdr_font
                    cell.fill = hdr_fill
                cell.alignment = align
            r_idx += 1
            
        # Adjust column widths
        for col in ws.columns:
            max_length = 0
            column = col[0].column_letter
            for cell in col:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except: pass
            ws.column_dimensions[column].width = max_length + 2

        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()
    except Exception as e:
        print(f"XLSX Error: {e}")
        return markdown_to_csv(content).encode("utf-8")

# ─── POST: generate report (chatbot/frontend use) ─────────────────────────────
@router.post("/generate")
def generate_report_post(req: ReportRequest, db: Session = Depends(get_db),
                         current_user: models.User = Depends(auth.get_current_user)):
    from agents.controller import DraftingAgent
    drafter = DraftingAgent(db)
    result = drafter.generate_report(req.report_type, {"department": req.department, "limit": req.limit})
    content = result["response"]

    # Cache it
    report = models.Report(
        title=f"{req.report_type.replace('_', ' ').title()} Report",
        report_type=req.report_type, generated_by=current_user.id,
        agent_used="drafting_agent", content=content)
    db.add(report); db.commit(); db.refresh(report)

    if req.output_format == "csv":
        csv_content = markdown_to_csv(content)
        return Response(csv_content, media_type="text/csv",
                        headers={"Content-Disposition": f'inline; filename="{req.report_type}_{datetime.now().strftime("%Y%m%d")}.csv"'})
    if req.output_format == "xlsx":
        xls = content_to_xlsx(content, req.report_type)
        return Response(xls, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": f'inline; filename="{req.report_type}_{datetime.now().strftime("%Y%m%d")}.xlsx"'})
    if req.output_format == "json":
        return {"report_id": report.id, "content": content, "report_type": req.report_type, "agent": "drafting_agent"}
    # default: return content
    return {"report_id": report.id, "content": content, "report_type": req.report_type}

# ─── GET: direct browser download ─────────────────────────────────────────────
@router.get("/download")
def download_report(
    report_type: str = Query("fee_collection"),
    fmt: str = Query("csv"),
    department: Optional[str] = Query(None),
    limit: Optional[int] = Query(None),
    report_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    """Direct GET download — works from browser links and chatbot action buttons"""
    from agents.controller import DraftingAgent

    # Try cached report first
    content = ""
    if report_id:
        cached = db.query(models.Report).filter(models.Report.id == report_id).first()
        if cached and cached.content:
            content = cached.content

    if not content:
        drafter = DraftingAgent(db)
        result = drafter.generate_report(report_type, {"department": department, "limit": limit})
        content = result["response"]
        # Cache it
        report = models.Report(title=f"{report_type.replace('_', ' ').title()} Report",
                               report_type=report_type, generated_by=current_user.id,
                               agent_used="drafting_agent", content=content)
        db.add(report); db.commit()

    fname = f"{report_type}_{datetime.now().strftime('%Y%m%d_%H%M')}"

    if fmt == "csv":
        csv_content = markdown_to_csv(content)
        return Response(csv_content, media_type="text/csv",
                        headers={"Content-Disposition": f'attachment; filename="{fname}.csv"'})
    elif fmt == "xlsx":
        xls = content_to_xlsx(content, report_type)
        return Response(xls, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": f'attachment; filename="{fname}.xlsx"'})
    elif fmt == "json":
        return Response(content=json.dumps({"content": content, "type": report_type}),
                        media_type="application/json",
                        headers={"Content-Disposition": f'inline; filename="{fname}.json"'})
    else:  # default: txt
        return Response(content, media_type="text/plain",
                        headers={"Content-Disposition": f'inline; filename="{fname}.txt"'})

# ─── GET: download by ID ───────────────────────────────────────────────────────
@router.get("/{report_id}/download")
def download_by_id(
    report_id: int, fmt: str = Query("csv"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user)
):
    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        from fastapi import HTTPException
        raise HTTPException(404, "Report not found")
    content = report.content or ""
    fname = f"{report.report_type}_{datetime.now().strftime('%Y%m%d')}"

    if fmt == "csv":
        return Response(markdown_to_csv(content), media_type="text/csv",
                        headers={"Content-Disposition": f'attachment; filename="{fname}.csv"'})
    elif fmt == "xlsx":
        return Response(content_to_xlsx(content, report.report_type),
                        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": f'attachment; filename="{fname}.xlsx"'})
    return Response(content, media_type="text/plain")

@router.get("/")
def list_reports(db: Session = Depends(get_db),
                 current_user: models.User = Depends(auth.get_current_user)):
    reports = db.query(models.Report).order_by(models.Report.created_at.desc()).limit(50).all()
    return [{"id": r.id, "title": r.title, "type": r.report_type,
             "generated_by": r.generated_by,
             "created_at": r.created_at.isoformat() if r.created_at else None} for r in reports]

@router.get("/audit")
def audit_summary(db: Session = Depends(get_db),
                  current_user: models.User = Depends(auth.get_current_user)):
    from agents.controller import DraftingAgent
    result = DraftingAgent(db).generate_report("audit")
    return {"content": result["response"]}
