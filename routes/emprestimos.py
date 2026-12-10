from flask import Blueprint,session,request,render_template,flash,redirect,url_for
from db import get_db_connection
import math,datetime
from datetime import date,datetime, timedelta

emprestimos_bp = Blueprint("emprestimos", __name__, url_prefix="/emprestimos")


@emprestimos_bp.route('/emprestimos')
def emprestimos():
    # 1. Obter parâmetros da URL (Query Strings)
    search = request.args.get('q', '').strip()
    sort_by = request.args.get('sort', 'id_emprestimo')
    order = request.args.get('dir', 'desc').lower()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    estado = request.args.get('estado', 'todos').strip()
    data_de = request.args.get('data_de', '').strip()
    data_ate = request.args.get('data_ate', '').strip()

    # 2. Validar colunas de ordenação (prevenção contra SQL Injection)
    allowed_columns = [
        'id_emprestimo', 'e.id_livro','e.id_copia_livro','nome_requisitante', 'titulo_livro', 'capa',
        'data_requisicao', 'data_dev_prev', 'data_dev_ocorrida', 'e.estado'
    ]
    if sort_by not in allowed_columns:
        sort_by = 'id_emprestimo'
    if order not in ['asc', 'desc']:
        order = 'asc'

    conn = get_db_connection()

    # 3. Construir filtro WHERE dinâmico
    conditions = []
    params = []

    if not session.get('is_admin'):
        conditions.append("e.id_requisitante = ?")
        params.append(session.get('user_id'))

    if search:
     conditions.append("(r.nome LIKE ? OR l.titulo LIKE ? OR CAST(e.id_emprestimo AS TEXT) LIKE ?)")
     like_val = f"%{search}%"
     params.extend([like_val, like_val, like_val])

    if estado and estado != 'todos':
     # Ajuste o nome da coluna ou valores conforme estão guardados na sua base de dados
     conditions.append("LOWER(e.estado) = ?")
     params.append(estado.lower())

    if data_de:
     conditions.append("DATE(e.data_requisicao) >= ?")
     params.append(data_de)

    if data_ate:
     conditions.append("DATE(e.data_requisicao) <= ?")
     params.append(data_ate)

    where_clause = ""
    if conditions:
     where_clause = "WHERE " + " AND ".join(conditions)

    # 4. Contar total de registos filtrados para a paginação
    total_items = conn.execute(
        f"""
        SELECT COUNT(*) 
        FROM emprestimo e
        JOIN requisitante r ON e.id_requisitante = r.id_requisitante
        JOIN exemplares_livro ex ON e.id_copia_livro = ex.id_copia_livro
        JOIN livro l ON ex.id_livro = l.id_livro
        {where_clause}
        """,
        params
    ).fetchone()[0]

    total_pages = max(1, math.ceil(total_items / per_page))
    page = max(1, min(page, total_pages))
    offset = (page - 1) * per_page

    # 5. Buscar apenas os registos da página atual ordenados
    query = f"""
        SELECT 
            e.id_emprestimo,
            l.id_livro,
            e.id_copia_livro,
            l.capa,
            r.nome AS nome_requisitante,
            l.titulo AS titulo_livro,
            e.data_requisicao,
            e.data_dev_prev,
            e.data_dev_ocorrida,
            e.estado
        FROM emprestimo e
        JOIN requisitante r ON e.id_requisitante = r.id_requisitante
        JOIN exemplares_livro ex ON e.id_copia_livro = ex.id_copia_livro
        JOIN livro l ON ex.id_livro = l.id_livro
        {where_clause}
        ORDER BY {sort_by} {order.upper()}
        LIMIT ? OFFSET ?
    """
    emprestimos = conn.execute(query, params + [per_page, offset]).fetchall()
    conn.close()

    # 6. Calcular índices para o rodapé ("A mostrar X a Y de Z")
    start_idx = offset + 1 if total_items > 0 else 0
    end_idx = min(offset + per_page, total_items)

    return render_template(
        'consultas/emprestimos.html',
        emprestimos=emprestimos,
        search=search,
        estado=estado,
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

@emprestimos_bp.route('/requisitar/<int:book_id>', methods=['POST'])
def requisitar(book_id):
    if 'user_id' not in session:
        flash('Precisa de iniciar sessão para requisitar.', 'error')
        return redirect(url_for('login'))

    user_id = session['user_id']
    data_dev_prev = request.form.get('data_dev_prev')
    data_requisicao = date.today().isoformat()

    if not data_dev_prev:
        flash('Por favor, selecione uma data prevista para devolução.', 'error')
        return redirect(url_for('catalogo.catalogo'))

    try:
        data_hoje = datetime.now().date()
        data_dev_prev = datetime.strptime(data_dev_prev, '%Y-%m-%d').date()
        
        if data_dev_prev <= data_hoje or data_dev_prev > data_hoje + timedelta(days=28):
            flash('A data de devolução deve ser entre amanhã e 4 semanas.', 'error')
            return redirect(url_for('catalogo.catalogo'))

    except ValueError:
          flash('Formato de data inválido.', 'error')
          return redirect(url_for('catalogo.catalogo'))

    conn = get_db_connection()
    # 1. Verificar se o utilizador já tem 3 empréstimos ativos
    ativos = conn.execute('''
        SELECT COUNT(*) as total
        FROM emprestimo e
        JOIN exemplares_livro ex ON e.id_copia_livro = ex.id_copia_livro
        WHERE e.id_requisitante = ? AND e.estado = 'Ativo'
    ''', (user_id,)).fetchone()['total']

    if ativos >= 3:
        conn.close()
        flash('Atingiu o limite máximo de 3 livros requisitados em simultâneo.', 'error')
        return redirect(url_for('catalogo.catalogo'))

    # 2. Verificar se o utilizador já tem uma cópia deste mesmo livro requisitada
    ja_tem_livro = conn.execute('''
        SELECT 1
        FROM emprestimo e
        JOIN exemplares_livro ex ON e.id_copia_livro = ex.id_copia_livro
        WHERE e.id_requisitante = ? AND ex.id_livro = ? AND e.estado = 'Ativo'
    ''', (user_id, book_id)).fetchone()

    if ja_tem_livro:
        conn.close()
        flash('Já tem um exemplar deste livro requisitado. Só pode requisitar livros diferentes.', 'error')
        return redirect(url_for('catalogo.catalogo'))

    # 3. Procurar um exemplar disponível para o livro selecionado
    exemplar = conn.execute(
        'SELECT id_copia_livro FROM exemplares_livro WHERE id_livro = ? AND estado = "disponivel" LIMIT 1',
        (book_id,)
    ).fetchone()

    if exemplar:
        conn.execute(
            'INSERT INTO emprestimo (id_requisitante, id_copia_livro, data_requisicao, data_dev_prev, estado) VALUES (?, ?, ?, ?, ?)',
            (user_id, exemplar['id_copia_livro'], data_requisicao, data_dev_prev,'Ativo')
        )
        conn.execute(
            'UPDATE exemplares_livro SET estado = "requisitado" WHERE id_copia_livro = ?',
            (exemplar['id_copia_livro'],)
        )
        conn.commit()
        flash('Livro requisitado com sucesso!', 'success')
    else:
        flash('Este livro já não tem exemplares disponíveis.', 'error')

    conn.close()
    return redirect(url_for('catalogo.catalogo'))


@emprestimos_bp.route('/devolver/<int:id_emprestimo>', methods=['POST'])
def devolver_livro(id_emprestimo):
    if 'user_id' not in session:
        flash('Precisa de iniciar sessão para realizar esta ação.', 'error')
        return redirect(url_for('login'))

    conn = get_db_connection()

     # Obter id_copia_livro, id_livro e id_utilizador
    
    emprestimo = conn.execute("""
        SELECT e.id_copia_livro, e.id_requisitante, el.id_livro 
        FROM emprestimo e
        JOIN exemplares_livro el ON e.id_copia_livro = el.id_copia_livro
        WHERE e.id_emprestimo = ?
    """, (id_emprestimo,)).fetchone()
    
    ja_avaliado = True
    if emprestimo:
        data_atual = datetime.now().strftime('%Y-%m-%d')

        # 3. Atualizar o estado do exemplar (ex: 'Disponível' ou 'Devolvido')
        conn.execute(
            "UPDATE exemplares_livro SET estado = 'disponivel' WHERE id_copia_livro = ?",
            (emprestimo['id_copia_livro'],)
        )
        conn.execute(
            "UPDATE emprestimo SET estado = 'Devolvido', data_dev_ocorrida = ? WHERE id_emprestimo = ?",
            (data_atual,id_emprestimo,)
        )
         # Verificar se o utilizador já deu feedback a este livro
        feedback_existente = conn.execute(
            "SELECT 1 FROM feedback WHERE id_requisitante = ? AND id_livro = ?",
            (emprestimo['id_requisitante'], emprestimo['id_livro'])
        ).fetchone()

        ja_avaliado = bool(feedback_existente)
        conn.commit()
        flash('Livro devolvido com sucesso!', 'success')

    conn.close()
    if emprestimo and not ja_avaliado:
        return redirect(url_for('emprestimos.emprestimos', abrir_feedback_livro=emprestimo['id_livro']))
    
    return redirect(url_for('emprestimos.emprestimos'))
