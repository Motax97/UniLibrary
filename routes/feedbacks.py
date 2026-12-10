from flask import Blueprint,session,request,render_template,flash,redirect,url_for
from db import get_db_connection,sqlite3
import math
from datetime import datetime

feedback_bp = Blueprint("feedbacks", __name__, url_prefix="/feedbacks")

@feedback_bp.route('/feedbacks')
def feedbacks():
    # 1. Obter parâmetros do URL (query string)
    search = request.args.get('q', '').strip()
    sort_by = request.args.get('sort', 'f.id_feedback')
    order = request.args.get('dir', 'desc').lower()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    classificacao = request.args.get('classificacao', 'todas').strip()
    data_de = request.args.get('data_de', '').strip()
    data_ate = request.args.get('data_ate', '').strip()

    # 2. Validar colunas de ordenação (prevenção contra SQL Injection)
    allowed_columns = [
        'f.id_feedback', 'r.nome', 'l.titulo', 
        'f.classificacao', 'f.data_feedback'
    ]
    if sort_by not in allowed_columns:
        sort_by = 'f.id_feedback'
    if order not in ['asc', 'desc']:
        order = 'desc'

    conn = get_db_connection()

    # 3. Construir filtro WHERE dinâmico
    conditions = []
    params = []

    # Caso o utilizador não seja admin, vê apenas os próprios feedbacks
    if not session.get('is_admin'):
        conditions.append("f.id_requisitante = ?")
        params.append(session.get('user_id'))

    if search:
        conditions.append("(r.nome LIKE ? OR l.titulo LIKE ? OR f.comentario LIKE ? OR CAST(f.id_feedback AS TEXT) LIKE ?)")
        like_val = f"%{search}%"
        params.extend([like_val, like_val, like_val, like_val])

    if classificacao and classificacao != 'todas':
        conditions.append("f.classificacao = ?")
        params.append(classificacao)

    if data_de:
        conditions.append("DATE(f.data_feedback) >= ?")
        params.append(data_de)

    if data_ate:
        conditions.append("DATE(f.data_feedback) <= ?")
        params.append(data_ate)

    where_clause = ""
    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    # 4. Contar total de registos filtrados para a paginação
    total_items = conn.execute(f"""
        SELECT COUNT(*)
        FROM feedback f
        JOIN requisitante r ON f.id_requisitante = r.id_requisitante
        JOIN livro l ON f.id_livro = l.id_livro
        {where_clause}
    """, params).fetchone()[0]

    total_pages = max(1, math.ceil(total_items / per_page))
    page = max(1, min(page, total_pages))
    offset = (page - 1) * per_page

    # 5. Buscar os registos paginados e ordenados
    query = f"""
        SELECT 
            f.id_feedback,
            f.id_requisitante,
            f.id_livro,
            r.nome AS nome_requisitante,
            l.titulo AS titulo_livro,
            f.classificacao,
            f.comentario,
            f.data_feedback
        FROM feedback f
        JOIN requisitante r ON f.id_requisitante = r.id_requisitante
        JOIN livro l ON f.id_livro = l.id_livro
        {where_clause}
        ORDER BY {sort_by} {order.upper()}
        LIMIT ? OFFSET ?
    """
    feedbacks_lista = conn.execute(query, params + [per_page, offset]).fetchall()
    conn.close()

    # 6. Calcular índices para o rodapé
    start_idx = offset + 1 if total_items > 0 else 0
    end_idx = min(offset + per_page, total_items)

    return render_template(
        "consultas/feedbacks.html",
        feedbacks=feedbacks_lista,
        search=search,
        classificacao=classificacao,
        data_de=data_de,
        data_ate=data_ate,
        sort_by=sort_by,
        order=order,
        page=page,
        per_page=per_page,
        total_items=total_items,
        total_pages=total_pages,
        start_idx=start_idx,
        end_idx=end_idx
    )



@feedback_bp.route('/dar_feedback', methods=['POST'])
def dar_feedback():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    id_livro = request.form.get('id_livro')
    classificacao = request.form.get('classificacao')
    comentario = request.form.get('comentario', '').strip()
    data_atual = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    if id_livro and classificacao:
        conn = get_db_connection()
        try:
            conn.execute("""
                INSERT INTO feedback (id_requisitante, id_livro, classificacao, comentario, data_feedback)
                VALUES (?, ?, ?, ?, ?)
            """, (session['user_id'], id_livro, float(classificacao), comentario, data_atual))
            conn.commit()
            flash("Obrigado pelo seu feedback!", "success")
        except sqlite3.IntegrityError:
            flash("Já avaliou este livro anteriormente.", "warning")
        finally:
            conn.close()

    return redirect(url_for('emprestimos.emprestimos'))