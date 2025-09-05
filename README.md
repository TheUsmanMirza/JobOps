# JobOps – Internal Ops Management System

A lightweight Django REST API system where internal teams (Sales, Technicians, Admins) manage and track operations through job flows, multi-step tasks, and linked assets (equipment or tools). The focus is on job lifecycle modeling and clear data relationships.

## Features

### 🔐 User Authentication & Role-Based Access
- **JWT-based authentication** using SimpleJWT
- **Three user roles**: Admin, Technician, Sales Agent
- **Permission-based access control**:
  - Only Admins can create/edit users
  - Only Admins/Sales Agents can create jobs
  - Only assigned Technicians can update job progress

### 📋 Jobs Management
- **Job lifecycle management** with status tracking
- **Multi-step tasks** with ordered execution
- **Equipment assignment** to specific tasks
- **Client information** and priority levels
- **Automatic status updates** based on task completion

### 🛠️ Equipment Management
- **Global equipment catalog** with categorization
- **Serial number tracking** and availability status
- **Many-to-many relationships** with job tasks
- **Equipment usage analytics**

### 📊 Daily Technician Dashboard
- **Personalized dashboard** for each technician
- **Upcoming and in-progress tasks** grouped by day
- **Equipment requirements** for each task
- **Real-time status updates**

### ⚡ Background Processing
- **Celery integration** for background tasks
- **Automatic overdue job detection** every 5 minutes
- **Redis backend** for task queuing

### 📈 Analytics & Reporting
- **Job completion analytics**
- **Equipment usage statistics**
- **Performance metrics**

## Tech Stack

- **Backend**: Django 5.2.6, Django REST Framework
- **Authentication**: SimpleJWT
- **Task Queue**: Celery with Redis
- **Database**: SQLite (development) / PostgreSQL (production)
- **API Documentation**: Built-in DRF browsable API

## Installation & Setup

### Prerequisites
- Python 3.8+
- Redis server (for Celery)

### 1. Clone the Repository
```bash
git clone <repository-url>
cd JobOps
```

### 2. Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Database Setup
```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. Load Sample Data
```bash
python manage.py load_sample_data
```

### 6. Create Superuser (Optional)
```bash
python manage.py createsuperuser
```

### 7. Start Redis Server
```bash
# On macOS with Homebrew
brew services start redis

# On Ubuntu/Debian
sudo systemctl start redis-server

# Or run Redis directly
redis-server
```

### 8. Start Celery Worker (In separate terminal)
```bash
source venv/bin/activate
celery -A JobOps worker --loglevel=info
```

### 9. Start Celery Beat (In separate terminal)
```bash
source venv/bin/activate
celery -A JobOps beat --loglevel=info
```

### 10. Run Development Server
```bash
python manage.py runserver
```

The API will be available at `http://localhost:8000/`

## API Endpoints

### Authentication
- `POST /api/auth/login/` - User login
- `POST /api/auth/logout/` - User logout
- `POST /api/auth/token/refresh/` - Refresh JWT token
- `GET /api/auth/profile/` - Get current user profile
- `POST /api/auth/change-password/` - Change password

### User Management (Admin Only)
- `GET /api/auth/users/` - List all users
- `POST /api/auth/users/` - Create new user
- `GET /api/auth/users/{id}/` - Get user details
- `PUT /api/auth/users/{id}/` - Update user
- `DELETE /api/auth/users/{id}/` - Delete user

### Equipment Management
- `GET /api/equipment/` - List equipment
- `POST /api/equipment/` - Create equipment (Admin only)
- `GET /api/equipment/{id}/` - Get equipment details
- `PUT /api/equipment/{id}/` - Update equipment (Admin only)
- `DELETE /api/equipment/{id}/` - Delete equipment (Admin only)
- `GET /api/equipment/simple/` - Simple equipment list for dropdowns

### Job Management
- `GET /api/jobs/` - List all jobs
- `POST /api/jobs/` - Create new job (Admin/Sales Agent only)
- `GET /api/jobs/{id}/` - Get job details
- `PUT /api/jobs/{id}/` - Update job (Admin/Sales Agent only)
- `DELETE /api/jobs/{id}/` - Delete job (Admin/Sales Agent only)

### Job Tasks
- `GET /api/jobs/{job_id}/tasks/` - List tasks for a job
- `POST /api/jobs/{job_id}/tasks/` - Create new task (Admin/Sales Agent only)
- `GET /api/jobs/tasks/{id}/` - Get task details
- `PUT /api/jobs/tasks/{id}/` - Update task
- `PATCH /api/jobs/tasks/{task_id}/status/` - Update task status (Assigned Technician only)

### Dashboard & Analytics
- `GET /api/jobs/technician-dashboard/` - Technician dashboard (Technicians only)
- `GET /api/jobs/analytics/` - Job analytics (Admin/Sales Agent only)

## Sample Users

After running `load_sample_data`, you can use these credentials:

| Role | Username | Password | Description |
|------|----------|----------|-------------|
| Admin | `admin` | `admin123` | Full system access |
| Sales Agent | `sales_agent` | `sales123` | Can create/manage jobs |
| Technician | `tech1` | `tech123` | Can update assigned tasks |
| Technician | `tech2` | `tech123` | Can update assigned tasks |

## Business Logic & Rules

### Job Lifecycle
1. **Pending**: Job created, tasks assigned
2. **In Progress**: At least one task is in progress
3. **Completed**: All tasks are completed
4. **Cancelled**: Job cancelled by admin/sales agent

### Task Management
- Tasks are executed in order (order field)
- Equipment can be assigned to tasks
- Only assigned technicians can update task status
- Completing a task automatically updates `completed_at` timestamp

### Overdue Detection
- Background task runs every 5 minutes
- Jobs past their `scheduled_date` are marked as overdue
- Only applies to pending/in-progress jobs

### Permission Rules
- **Admins**: Full access to all features
- **Sales Agents**: Can create/manage jobs, view analytics
- **Technicians**: Can only update their assigned tasks and view dashboard

## API Usage Examples

### Login
```bash
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}'
```

### Create Job
```bash
curl -X POST http://localhost:8000/api/jobs/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "New Installation Job",
    "description": "Install new equipment",
    "client_name": "Test Client",
    "priority": "high",
    "assigned_to_id": 3,
    "scheduled_date": "2024-01-15T10:00:00Z"
  }'
```

### Technician Dashboard
```bash
curl -X GET http://localhost:8000/api/jobs/technician-dashboard/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

## Development Notes

### Design Decisions

1. **Role-based Permissions**: Used custom permission classes instead of Django groups for simpler role management
2. **Job-Task Relationship**: One-to-many relationship with ordered tasks for clear workflow
3. **Equipment Assignment**: Many-to-many relationship allows flexible equipment sharing
4. **Overdue Detection**: Background task approach ensures real-time updates without performance impact
5. **JWT Authentication**: Stateless authentication suitable for API-first architecture

### Database Schema
- **Users**: Extended Django User with role field
- **Jobs**: Main work orders with status tracking
- **JobTasks**: Individual steps within jobs
- **Equipment**: Global catalog with reusable items

### Future Enhancements
- File attachments for jobs/tasks
- Real-time notifications
- Mobile app integration
- Advanced reporting dashboard
- Integration with external calendar systems

## Testing

Run the test suite:
```bash
# Using pytest (recommended)
pytest

# Using Django test runner
python manage.py test
```

## Docker Deployment

The application is fully containerized and ready for deployment. See [DOCKER_README.md](DOCKER_README.md) for detailed instructions.

### Quick Start with Docker

1. **Development**
   ```bash
   cp env.example .env
   docker-compose up -d
   ```

2. **Production**
   ```bash
   cp env.example .env
   # Edit .env with production values
   ./scripts/deploy.sh
   ```

### CI/CD Pipeline

The project includes a complete GitHub Actions CI/CD pipeline that:
- Runs comprehensive tests with PostgreSQL and Redis
- Builds and pushes Docker images to GitHub Container Registry
- Performs security vulnerability scanning
- Supports automated deployment

#### Pipeline Setup

1. **Repository Configuration**
   - Pipeline triggers on pushes to `main` and `develop` branches
   - Pull requests to `main` branch also trigger tests
   - Uses GitHub Container Registry (`ghcr.io`) for Docker images

2. **Required Secrets**
   - `GITHUB_TOKEN`: Automatically provided by GitHub Actions
   - No additional secrets required for basic functionality

#### Pipeline Steps

1. **Test Job**
   - Sets up PostgreSQL 15 and Redis 7 services
   - Installs Python 3.11 and dependencies
   - Runs pytest with coverage reporting
   - Uploads coverage to Codecov

2. **Build & Push Job** (main branch only)
   - Builds Docker image using Docker Buildx
   - Pushes to GitHub Container Registry
   - Tags images with branch, SHA, and semantic versioning
   - Enables caching for faster builds

3. **Security Scan Job** (main branch only)
   - Runs Trivy vulnerability scanner on Docker image
   - Uploads results to GitHub Security tab
   - Generates SARIF reports for security analysis

#### Manual Setup

To enable the CI/CD pipeline:

1. **Enable GitHub Actions** in repository settings
2. **Set up Codecov** (optional) for coverage reporting
3. **Configure branch protection** rules for `main` branch
4. **Review security scan results** in GitHub Security tab

## Production Deployment

### Docker Deployment (Recommended)

1. **Set up environment variables**
   ```bash
   cp env.example .env
   # Configure production values
   ```

2. **Deploy with Docker Compose**
   ```bash
   docker-compose -f docker-compose.prod.yml up -d
   ```

### Traditional Deployment

1. **Environment Variables**: Use environment variables for sensitive settings
2. **Database**: Switch to PostgreSQL for production
3. **Static Files**: Configure proper static file serving with WhiteNoise
4. **Security**: Update security settings in `settings.py`
5. **Monitoring**: Add logging and monitoring solutions


