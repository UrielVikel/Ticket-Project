from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
import logging

logging.basicConfig(level=logging.INFO)


app = FastAPI()

tickets = [
    {
    "id": 1,
    "customer_name": "David",
    "title": "Internet problem",
    "description": "No internet connection",
    "priority": "HIGH",
    "status": "OPEN"
}
]

@app.middleware("http")
async def log_requests(request: Request, call_next):
    response = await call_next(request)
    logging.info(request.method + " " + request.url.path + " -> " + str(response.status_code))
    return response

class Ticket(BaseModel):
    customer_name: str
    title: str
    description: str
    priority: str

@app.post("/tickets", status_code=201)
def create_ticket(ticket: Ticket):
    print(ticket)
    if not ticket.customer_name.strip() or not ticket.title.strip():
        raise HTTPException(status_code=422, detail="invalid name or title")
    if len(ticket.description) < 5:
        raise HTTPException(status_code=422, detail="invalid description")
    if ticket.priority not in ["HIGH", "LOW", "MEDIUM"]:
        raise HTTPException(status_code=422, detail="invalid priority")
    new_ticket = {}
    new_ticket["id"] = max([t["id"] for t in tickets], default=0) + 1
    new_ticket["customer_name"] = ticket.customer_name
    new_ticket["title"] = ticket.title
    new_ticket["description"] = ticket.description
    new_ticket["priority"] = ticket.priority
    new_ticket["status"] = "OPEN"
    tickets.append(new_ticket)
    return new_ticket

@app.get("/tickets", status_code=200)
def get_all_tickets(priority:str | None = None , status: str | None = None):
    if priority and not status:
        result_priority = [t for t in tickets if t["priority"] == priority]
        return result_priority
    if status and not priority:
        result_status = [t for t in tickets if t["status"] == status]
        return result_status
    if status and priority:
        result = [t for t in tickets if t["status"] == status and t["priority"] == priority]
        return result
    return tickets

@app.get("/tickets/summary")
def ticket_summary():
    total = 0
    open_ = 0
    in_progress = 0
    closed = 0
    high_priority_active = 0
    for ticket in tickets:
        total += 1
        if ticket["status"] == "OPEN":
            open_ += 1
        if ticket["status"] == "IN_PROGRESS":
            in_progress += 1
        if ticket["status"] == "CLOSED":
            closed += 1
        if ticket["priority"] == "HIGH":
            high_priority_active += 1
    return {
        "total": total,
        "open": open_,
        "in_progress": in_progress,
        "closed": closed,
        "high_priority_active": high_priority_active
    }

@app.get("/tickets/{ticket_id}")
def get_ticket_id(ticket_id:int):
    for ticket in tickets:
        if ticket["id"] == ticket_id:
            return ticket
    raise HTTPException(status_code=404, detail="Ticket not found")

@app.patch("/tickets/{ticket_id}/status")
def update_status(ticket_id:int, status:str):
    for ticket in tickets:
        if ticket["id"] == ticket_id:
            if status not in ["IN_PROGRESS", "OPEN", "CLOSED"]:
                raise HTTPException(status_code=422, detail="status not found")
            elif ticket["status"] == status:
                raise HTTPException(status_code=409, detail="The same status")
            elif ticket["status"] == "IN_PROGRESS" and status != "CLOSED":
                raise HTTPException(status_code=409, detail="Invalid status")
            elif ticket["status"] == "CLOSED":
                raise HTTPException(status_code=409, detail="Invalid status, is already closed")
            ticket["status"] = status
            return {"status": ticket["status"]}
    raise HTTPException(status_code=404, detail="ticket not found")

@app.delete("/tickets/{ticket_id}", status_code=204)
def delate_ticket(ticket_id:int):
    for ticket in tickets:
        if ticket["id"] == ticket_id:
            if ticket["status"] != "CLOSED":
                raise HTTPException(status_code=409, detail="Invalid status")
            tickets.remove(ticket)
            return "Remove"
    raise HTTPException(status_code=404, detail="Ticket not found")
