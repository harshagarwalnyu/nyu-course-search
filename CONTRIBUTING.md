# Contributing to NYU Navigator

Welcome, Engineer. This project is maintained under **The Apex Architect** standards. We value precision, robustness, and scalability.

## Architecture Standards

### Backend (FastAPI)
- **Type Safety:** All endpoints must use Pydantic models for request/response validation.
- **ORM:** Use SQLAlchemy for all database interactions. No raw SQL strings.
- **Scrapers:** New scrapers must inherit from `app.scraper.base.Scraper` and implement the `scrape()` method.

### Frontend (React + TS)
- **Components:** Functional components with TypeScript interfaces.
- **Styling:** Tailwind CSS utility classes. Avoid custom CSS files unless absolutely necessary.
- **State:** Use TanStack Query (React Query) for server-state management.

## Development Workflow

1. **Local Setup:**
   - Use `docker-compose up` for the full stack.
   - Run `pytest` in the `backend/` directory before pushing.

2. **Code Quality:**
   - Adhere to **SOLID** principles.
   - Every new feature MUST include a corresponding test file in `backend/tests/`.

3. **PR Process:**
   - Ensure the `docker-compose` build passes.
   - Document all API changes in the `/docs` (OpenAPI).

---
*Elevate the code. Solve for the future.*
