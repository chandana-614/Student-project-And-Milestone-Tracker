# Student Project & Milestone Tracker

A full-stack Django web application that streamlines academic project management by enabling project registration, guide allocation, milestone tracking, evaluation workflows, publication management, and progress analytics through a centralized role-based platform.

---

## Project Overview

The Student Project & Milestone Tracker digitizes the complete lifecycle of academic capstone projects. It provides dedicated dashboards for students, guides, coordinators, and administrators, enabling efficient project management, document submission, evaluation, approval, and publication tracking.

---

## Features

### Project Registration
- Register new capstone projects
- Team member management
- Domain selection (AI/ML, IoT, Web Development, etc.)
- Duplicate project title validation

### Guide Management
- Guide allocation through administrator dashboard
- Faculty assignment using dropdown selection
- Guide-wise project management

### Milestone Tracking
- Five project milestones:
  - Synopsis
  - Phase I
  - Phase II
  - Final Report
  - Publication
- PDF/DOC/ZIP upload support
- Upload status tracking
- Report download support

### Evaluation Workflow
- Guide evaluation with comments and ratings
- Coordinator approval process
- Publication status management
- Certificate upload and management

### Reporting
- CSV export
- Filter by:
  - Guide
  - Domain
  - Publication Status
- Progress reports

### Analytics
- Project completion visualization
- Progress dashboard using Chart.js

### Additional Features
- AJAX-based duplicate title validation
- Version history for uploaded files
- Notification system using Django Signals
- Responsive Bootstrap 5 interface

---

## Technology Stack

- Django
- Python
- HTML
- CSS
- Bootstrap 5
- JavaScript
- Chart.js
- SQLite
- Django Reversion

---

## User Roles

### Student
- Register academic projects
- Upload milestone documents
- Track submission status
- View guide evaluations and project progress

### Guide
- View assigned student projects
- Evaluate milestones
- Provide ratings and comments
- Recommend projects for coordinator approval

### Coordinator
- Review guide evaluations
- Approve or reject submitted milestones
- Manage publication status
- Upload certificates
- Monitor overall project progress

### Administrator
- Manage students, guides, and coordinators
- Allocate guides to project teams
- Manage project records
- Generate reports and export project data

---

## Project Workflow

```text
Student Registration
        │
        ▼
Project Registration
        │
        ▼
Guide Allocation
        │
        ▼
Milestone Uploads
        │
        ▼
Guide Evaluation
        │
        ▼
Coordinator Approval
        │
        ▼
Publication & Certificate Management
```

---

## Future Enhancements

- Email Notifications
- Cloud Storage Integration
- Role-Based Authentication with JWT
- AI-Based Project Recommendation
- Plagiarism Detection
- Mobile Application

---

## Authors

- **G O Chandana**

Department of Computer Science and Engineering  
SJB Institute of Technology, Bengaluru
