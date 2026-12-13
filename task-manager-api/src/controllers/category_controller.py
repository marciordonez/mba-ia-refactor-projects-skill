import logging

from sqlalchemy import func

from src.database import db
from src.middlewares.error_handler import NotFoundError, ValidationError
from src.models.category import Category
from src.models.task import Task

logger = logging.getLogger(__name__)

_VALID_COLOR_RE = None


def _validate_color(color):
    if not (isinstance(color, str) and len(color) == 7 and color.startswith('#')):
        raise ValidationError('Cor deve estar no formato #RRGGBB')


def list_categories():
    task_counts = dict(db.session.execute(
        db.select(Task.category_id, func.count()).group_by(Task.category_id)
    ).all())
    categories = Category.query.all()
    result = []
    for cat in categories:
        data = cat.to_dict()
        data['task_count'] = task_counts.get(cat.id, 0)
        result.append(data)
    return result


def create_category(data):
    if not data:
        raise ValidationError('Dados inválidos')
    name = data.get('name')
    if not name:
        raise ValidationError('Nome é obrigatório')

    color = data.get('color', '#000000')
    _validate_color(color)

    cat = Category(
        name=name,
        description=data.get('description', ''),
        color=color,
    )
    db.session.add(cat)
    db.session.commit()
    return cat.to_dict()


def update_category(cat_id, data):
    cat = db.session.get(Category, cat_id)
    if not cat:
        raise NotFoundError('Categoria não encontrada')
    if not data:
        raise ValidationError('Dados inválidos')

    if 'name' in data:
        cat.name = data['name']
    if 'description' in data:
        cat.description = data['description']
    if 'color' in data:
        _validate_color(data['color'])
        cat.color = data['color']

    db.session.commit()
    return cat.to_dict()


def delete_category(cat_id):
    cat = db.session.get(Category, cat_id)
    if not cat:
        raise NotFoundError('Categoria não encontrada')
    Task.query.filter_by(category_id=cat_id).update({'category_id': None})
    db.session.delete(cat)
    db.session.commit()
    return {'message': 'Categoria deletada'}
