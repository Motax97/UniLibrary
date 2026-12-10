from flask import Blueprint,session,request,render_template,flash,redirect,url_for
from db import get_db_connection,sqlite3
import math
from datetime import datetime

pagamentos_bp = Blueprint("pagamentos", __name__, url_prefix="/pagamentos")

@pagamentos_bp.route('/pagamentos')
def pagamentos():
    # 1. Obter parâmetros da URL (query string)
    search = request.args.get('q', '').strip()
    sort_by = request.args.get('sort', 'p.id_pagamento')
    order = request.args.get('dir', 'desc').lower()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    metodo = request.args.get('metodo', 'todos').strip()
    data_de = request.args.get('data_de', '').strip()
    data_ate = request.args.get('data_ate', '').strip()

    # 2. Validar colunas de ordenação (prevenção contra SQL Injection)
    allowed_columns = [
        'p.id_pagamento', 'p.id_multa', 'r.nome', 'p.valor_pago', 
        'p.data', 'p.metodo', 'p.referencia_transacao'
    ]
    if sort_by not in allowed_columns:
        sort_by = 'p.id_pagamento'
    if order not in ['asc', 'desc']:
        order = 'desc'

    conn = get_db_connection()

    # 3. Construir filtro WHERE dinâmico
    conditions = []
    params = []

    # Restringir a visualização caso não seja administrador
    if not session.get('is_admin'):
        conditions.append("e.id_requisitante = ?")
        params.append(session.get('user_id'))

    if search:
        conditions.append("""(
            r.nome LIKE ? OR 
            p.referencia_transacao LIKE ? OR 
            CAST(p.id_pagamento AS TEXT) LIKE ? OR 
            CAST(p.id_multa AS TEXT) LIKE ?
        )""")
        like_val = f"%{search}%"
        params.extend([like_val, like_val, like_val, like_val])

    if metodo and metodo != 'todos':
        conditions.append("LOWER(p.metodo) = ?")
        params.append(metodo.lower())

    if data_de:
        conditions.append("DATE(p.data) >= ?")
        params.append(data_de)

    if data_ate:
        conditions.append("DATE(p.data) <= ?")
        params.append(data_ate)

    where_clause = ""
    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    # 4. Contar total de registos filtrados para a paginação
    total_items = conn.execute(f"""
        SELECT COUNT(*)
        FROM pagamento p
        JOIN multa m ON p.id_multa = m.id_multa
        JOIN emprestimo e ON m.id_emprestimo = e.id_emprestimo
        JOIN requisitante r ON e.id_requisitante = r.id_requisitante
        {where_clause}
    """, params).fetchone()[0]

    total_pages = max(1, math.ceil(total_items / per_page))
    page = max(1, min(page, total_pages))
    offset = (page - 1) * per_page

    # 5. Buscar os registos de pagamentos
    query = f"""
        SELECT
            p.id_pagamento,
            p.id_multa,
            r.nome AS requisitante_nome,
            p.valor_pago,
            p.data,
            p.metodo,
            p.referencia_transacao
        FROM pagamento p
        JOIN multa m ON p.id_multa = m.id_multa
        JOIN emprestimo e ON m.id_emprestimo = e.id_emprestimo
        JOIN requisitante r ON e.id_requisitante = r.id_requisitante
        {where_clause}
        ORDER BY {sort_by} {order.upper()}
        LIMIT ? OFFSET ?
    """
    pagamentos_lista = conn.execute(query, params + [per_page, offset]).fetchall()
    conn.close()

    # 6. Calcular índices para o rodapé
    start_idx = offset + 1 if total_items > 0 else 0
    end_idx = min(offset + per_page, total_items)

    return render_template(
        "consultas/pagamentos.html",
        pagamentos=pagamentos_lista,
        search=search,
        metodo=metodo,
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


@pagamentos_bp.route('/registar_pagamento', methods=['POST'])
def registar_pagamento():
    id_multa = request.form.get('id_multa')
    valor = request.form.get('valor')
    data_pagamento = request.form.get('data_pagamento')
    metodo = request.form.get('metodo')
    referencia = request.form.get('referencia_transacao') or None

    conn = get_db_connection()
    # 1. Inserir registo na tabela de pagamentos:
    conn.execute("""
        INSERT INTO Pagamento (id_multa, valor_pago, data, metodo, referencia_transacao)
        VALUES (?, ?, ?, ?, ?)
    """, (id_multa, valor, data_pagamento, metodo, referencia))

    # 2. Atualizar o estado da multa para 'Devolvido' (ou 'Pago'):
    conn.execute("UPDATE multa SET situacao = 'Pago' WHERE id_multa = id_multa;")
    conn.commit()
    conn.close()

    flash(f'Pagamento da multa #{id_multa} ({metodo}) registado com sucesso!', 'success')
    return redirect(url_for('multas'))