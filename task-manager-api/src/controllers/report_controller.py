import logging
from datetime import timedelta

from sqlalchemy import func

from src.database import db
from src.middlewares.error_handler import NotFoundError
from src.models.category import Category
from src.models.task import CLOSED_STATUSES, Task
from src.models.user import User
from src.utils.dates import utcnow

logger = logging.getLogger(__name__)


def get_summary():
    status_counts = dict(db.session.execute(
        db.select(Task.status, func.count()).group_by(Task.status)
    ).all())
    total_tasks = sum(status_counts.values())

    priority_counts = dict(db.session.execute(
        db.select(Task.priority, func.count()).group_by(Task.priority)
    ).all())

    total_users = User.query.count()
    total_categories = Category.query.count()

    now = utcnow()
    overdue_tasks = db.session.execute(
        db.select(Task).where(
            Task.due_date.isnot(None),
            Task.due_date < now,
            Task.status.notin_(list(CLOSED_STATUSES)),
        )
    ).scalars().all()
    overdue_list = [
        {
            'id': task.id,
            'title': task.title,
            'due_date': str(task.due_date),
            'days_overdue': (now - task.due_date).days,
        }
        for task in overdue_tasks
    ]

    seven_days_ago = now - timedelta(days=7)
    recent_created = Task.query.filter(Task.created_at >= seven_days_ago).count()
    recent_done = Task.query.filter(
        Task.status == 'done', Task.updated_at >= seven_days_ago
    ).count()

    all_user_tasks = dict(db.session.execute(
        db.select(Task.user_id, func.count()).group_by(Task.user_id)
    ).all())
    done_user_tasks = dict(db.session.execute(
        db.select(Task.user_id, func.count()).where(Task.status == 'done').group_by(Task.user_id)
    ).all())

    users = User.query.all()
    user_stats = []
    for user in users:
        total = all_user_tasks.get(user.id, 0)
        completed = done_user_tasks.get(user.id, 0)
        user_stats.append({
            'user_id': user.id,
            'user_name': user.name,
            'total_tasks': total,
            'completed_tasks': completed,
            'completion_rate': round((completed / total) * 100, 2) if total > 0 else 0,
        })

    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks': total_tasks,
            'total_users': total_users,
            'total_categories': total_categories,
        },
        'tasks_by_status': {
            'pending': status_counts.get('pending', 0),
            'in_progress': status_counts.get('in_progress', 0),
            'done': status_counts.get('done', 0),
            'cancelled': status_counts.get('cancelled', 0),
        },
        'tasks_by_priority': {
            'critical': priority_counts.get(1, 0),
            'high': priority_counts.get(2, 0),
            'medium': priority_counts.get(3, 0),
            'low': priority_counts.get(4, 0),
            'minimal': priority_counts.get(5, 0),
        },
        'overdue': {
            'count': len(overdue_list),
            'tasks': overdue_list,
        },
        'recent_activity': {
            'tasks_created_last_7_days': recent_created,
            'tasks_completed_last_7_days': recent_done,
        },
        'user_productivity': user_stats,
    }


def get_user_report(user_id):
    user = db.session.get(User, user_id)
    if not user:
        raise NotFoundError('Usuário não encontrado')

    tasks = Task.query.filter_by(user_id=user_id).all()
    total = len(tasks)
    done = pending = in_progress = cancelled = overdue = high_priority = 0

    for task in tasks:
        if task.status == 'done':
            done += 1
        elif task.status == 'pending':
            pending += 1
        elif task.status == 'in_progress':
            in_progress += 1
        elif task.status == 'cancelled':
            cancelled += 1

        if task.priority <= 2:
            high_priority += 1

        if task.is_overdue():
            overdue += 1

    return {
        'user': {
            'id': user.id,
            'name': user.name,
            'email': user.email,
        },
        'statistics': {
            'total_tasks': total,
            'done': done,
            'pending': pending,
            'in_progress': in_progress,
            'cancelled': cancelled,
            'overdue': overdue,
            'high_priority': high_priority,
            'completion_rate': round((done / total) * 100, 2) if total > 0 else 0,
        },
    }
