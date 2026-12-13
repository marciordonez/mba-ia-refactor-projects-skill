import logging
import re
from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import joinedload

from src.database import db
from src.middlewares.error_handler import NotFoundError, ValidationError
from src.models.category import Category
from src.models.task import (
    CLOSED_STATUSES,
    DEFAULT_PRIORITY,
    MAX_TITLE_LENGTH,
    MIN_TITLE_LENGTH,
    VALID_STATUSES,
    Task,
)
from src.models.user import User
from src.utils.dates import utcnow

logger = logging.getLogger(__name__)


def _parse_due_date(value):
    try:
        return datetime.strptime(value, '%Y-%m-%d')
    except (ValueError, TypeError):
        raise ValidationError('Formato de data inválido. Use YYYY-MM-DD')


def _validate_title(title):
    if not title:
        raise ValidationError('Título é obrigatório')
    if len(title) < MIN_TITLE_LENGTH:
        raise ValidationError('Título muito curto')
    if len(title) > MAX_TITLE_LENGTH:
        raise ValidationError('Título muito longo')


def list_tasks():
    tasks = db.session.execute(
        db.select(Task).options(joinedload(Task.user), joinedload(Task.category))
    ).scalars().all()
    return [task.to_dict_with_relations() for task in tasks]


def get_task(task_id):
    task = db.session.get(Task, task_id)
    if not task:
        raise NotFoundError('Task não encontrada')
    data = task.to_dict()
    data['overdue'] = task.is_overdue()
    return data


def create_task(data):
    if not data:
        raise ValidationError('Dados inválidos')

    title = data.get('title')
    _validate_title(title)

    status = data.get('status', 'pending')
    if status not in VALID_STATUSES:
        raise ValidationError('Status inválido')

    priority = data.get('priority', DEFAULT_PRIORITY)
    if not isinstance(priority, int) or priority < 1 or priority > 5:
        raise ValidationError('Prioridade deve ser entre 1 e 5')

    user_id = data.get('user_id')
    if user_id and not db.session.get(User, user_id):
        raise NotFoundError('Usuário não encontrado')

    category_id = data.get('category_id')
    if category_id and not db.session.get(Category, category_id):
        raise NotFoundError('Categoria não encontrada')

    task = Task(
        title=title,
        description=data.get('description', ''),
        status=status,
        priority=priority,
        user_id=user_id,
        category_id=category_id,
    )

    due_date = data.get('due_date')
    if due_date:
        task.due_date = _parse_due_date(due_date)

    tags = data.get('tags')
    if tags:
        task.tags = ','.join(tags) if isinstance(tags, list) else tags

    db.session.add(task)
    db.session.commit()
    logger.info('Task criada: %s - %s', task.id, task.title)
    return task.to_dict()


def update_task(task_id, data):
    task = db.session.get(Task, task_id)
    if not task:
        raise NotFoundError('Task não encontrada')
    if not data:
        raise ValidationError('Dados inválidos')

    if 'title' in data:
        _validate_title(data['title'])
        task.title = data['title']

    if 'description' in data:
        task.description = data['description']

    if 'status' in data:
        if data['status'] not in VALID_STATUSES:
            raise ValidationError('Status inválido')
        task.status = data['status']

    if 'priority' in data:
        if not isinstance(data['priority'], int) or data['priority'] < 1 or data['priority'] > 5:
            raise ValidationError('Prioridade deve ser entre 1 e 5')
        task.priority = data['priority']

    if 'user_id' in data:
        if data['user_id'] and not db.session.get(User, data['user_id']):
            raise NotFoundError('Usuário não encontrado')
        task.user_id = data['user_id']

    if 'category_id' in data:
        if data['category_id'] and not db.session.get(Category, data['category_id']):
            raise NotFoundError('Categoria não encontrada')
        task.category_id = data['category_id']

    if 'due_date' in data:
        task.due_date = _parse_due_date(data['due_date']) if data['due_date'] else None

    if 'tags' in data:
        task.tags = ','.join(data['tags']) if isinstance(data['tags'], list) else data['tags']

    task.updated_at = utcnow()
    db.session.commit()
    logger.info('Task atualizada: %s', task.id)
    return task.to_dict()


def delete_task(task_id):
    task = db.session.get(Task, task_id)
    if not task:
        raise NotFoundError('Task não encontrada')
    db.session.delete(task)
    db.session.commit()
    logger.info('Task deletada: %s', task_id)
    return {'message': 'Task deletada com sucesso'}


def search_tasks(query='', status='', priority='', user_id=''):
    q = db.select(Task)
    if query:
        q = q.where(db.or_(
            Task.title.like(f'%{query}%'),
            Task.description.like(f'%{query}%'),
        ))
    if status:
        q = q.where(Task.status == status)
    if priority:
        q = q.where(Task.priority == int(priority))
    if user_id:
        q = q.where(Task.user_id == int(user_id))
    return [task.to_dict() for task in db.session.execute(q).scalars().all()]


def get_stats():
    status_counts = dict(db.session.execute(
        db.select(Task.status, func.count()).group_by(Task.status)
    ).all())
    total = sum(status_counts.values())

    overdue_count = db.session.execute(
        db.select(func.count()).select_from(Task).where(
            Task.due_date.isnot(None),
            Task.due_date < utcnow(),
            Task.status.notin_(list(CLOSED_STATUSES)),
        )
    ).scalar()

    done = status_counts.get('done', 0)
    return {
        'total': total,
        'pending': status_counts.get('pending', 0),
        'in_progress': status_counts.get('in_progress', 0),
        'done': done,
        'cancelled': status_counts.get('cancelled', 0),
        'overdue': overdue_count,
        'completion_rate': round((done / total) * 100, 2) if total > 0 else 0,
    }
