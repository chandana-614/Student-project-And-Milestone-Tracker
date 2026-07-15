# Student Project & Milestone Tracker

## Core Goal
Build a centralized Django web app where student teams upload capstone project milestones, admin allots guides via dropdowns, guides evaluate via forms, coordinators approve, and publication status + certificates + reports are managed.

## MVP Scope & Features Included

✅ **1. Project Registration**
- Form: title, team members, domain (AI/ML/IoT)
- Server-side title uniqueness check

✅ **2. Guide Allotment (Admin Page)**
- Admin view: dropdown of all faculties + dropdown of student groups
- Assign guide to project

✅ **3. Milestone Uploads**
- 5 stages: Synopsis, Phase 1, Phase 2, Final Report, Publication
- File upload (PDF/DOC/ZIP ≤50MB) per stage
- Intermediate + Final Report uploads showing upload status (✅/❌) and accessible via URL

✅ **4. Evaluation Workflow**
- Guide evaluation form (rating + comments)
- Coordinator approval form (after guide)
- Publication status dropdown + certificate copy upload

✅ **5. CSV Export**
- Filter by guide/domain/publication status
- Export: title, team, marks, status, publication

✅ **6. Responsive UI**
- Mobile-friendly dashboard & forms using Bootstrap 5 via CDN and base.html with `{% block content %}`

### 🚀 Nice-to-Have / Bonus Features Included
- **Versioning (`django-reversion`)**: Shows file history; prevents overwrite using `@reversion.create_revision()` decorator.
- **Signal Notification**: Emails/notifies coordinator when guide submits evaluation using Django Signals (`post_save`).
- **AJAX Title Search**: Real-time duplicate check as user types using `fetch('/api/check-title/?q=...')`.
- **Progress Visualization**: Chart.js graphs showing analytics and completion metrics.

---

## 🎯 CO Mapping

| Course Outcome | How This Project Demonstrates It | SDG Target Addressed |
| :--- | :--- | :--- |
| **CO1: MVT Architecture** | URL routing for registration, guide allotment, evaluation, export endpoints | SDG 4.4 (Skills for employment) |
| **CO2: Models & Forms** | Project/Evaluation models + validated forms with file uploads + sequential workflow | SDG 9.5 (Research capacity) |
| **CO3: Template Inheritance** | Reusable base.html + admin/guide/coordinator dashboard views | SDG 4.5 (Equitable access) |
| **CO4: Non-HTML Output** | CSV export with filtered querysets + certificate/receipt file handling | SDG 16.6 (Effective institutions) |
| **CO5: AJAX Integration** | (Bonus) Real-time title validation without page refresh | SDG 9.5 (Innovation infrastructure) |

---

## 📝 SDG Justification

“Our Student Project & Milestone Tracker advances SDG 4: Quality Education (Target 4.4) by digitizing capstone project management with structured guide allotment, evaluation workflows, and publication tracking — enabling students to develop industry-aligned software engineering practices. The CSV export and certificate management (CO4) support SDG 16: Peace, Justice & Strong Institutions (Target 16.6) by providing transparent, filterable progress reports and verifiable publication records for institutional accountability. Built with Django's validated forms (CO2) and sequential approval logic, the system ensures equitable access (SDG 4.5) for all student teams while promoting transparent, auditable academic processes aligned with outcome-based education goals.”
