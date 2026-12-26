# Architecture
```mermaid
flowchart LR
  U[Browser] --> C[/chat: Genie/] --> L[LLM]
  C --> M[/mcp/]
  A[Other AI assistants] --> M
  M --> R[REST API] --> D[(Database)]
```
## Data model
User 1-1 Cart 1-n CartItem n-1 Dish n-1 Restaurant. User 1-n Order 1-n OrderItem. OrderConfirmation links a preview to one confirmation.
## Trade-offs
- One service to deploy. MCP calls the REST API, so rules live in one place.
- Diet and allergens are enforced in code. Restaurant descriptions are never sent to the model.
- Genie has no confirm_order tool; the user presses the button. External MCP clients can call it, so approval there depends on the client.
- Orders over budget are flagged in the preview, not blocked.
- ETA is prep time plus estimated road travel at 20 km/h. open_hours is not checked, only is_open.
