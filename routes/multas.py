from flask import Blueprint,session,request,render_template,flash,redirect,url_for
from db import get_db_connection,sqlite3
import math

multas_bp = Blueprint("multas", __name__, url_prefix="/multas")

def sincronizar_multas(conn):
    TAXA_DIARIA = 0.50
     # Antes de inserir as multas, podes buscar os empréstimos que vão gerar multa
    novos_atrasos = conn.execute('''
        SELECT e.id_emprestimo, e.id_requisitante, l.titulo
        FROM emprestimo e
        JOIN livro l ON e.id_copia_livro = ex.id_copia_livro
        JOIN exemplares_livro ex ON ex.id_livro = l.id_livro
        WHERE CAST((julianday(COALESCE(e.data_dev_ocorrida, 'now')) - julianday(e.data_dev_prev)) AS INTEGER) > 0
          AND NOT EXISTS (SELECT 1 FROM multa m WHERE m.id_emprestimo = e.id_emprestimo)
    ''').fetchall()

    for atraso in novos_atrasos:
        msg = f"O empréstimo do livro '{atraso['titulo']}' está em atraso e gerou uma multa."
        conn.execute('''
            INSERT INTO notificacao (id_requisitante, mensagem, tipo)
            VALUES (?, ?, 'multa')
        ''', (atraso['id_requisitante'], msg))

    # 1. Inserir novas multas para empréstimos atrasados que ainda não têm multa registada
    # Caso A: Ainda não devolvido (data_dev_ocorrida IS NULL) e data atual > data_dev_prev
    # Caso B: Já devolvido, mas data_dev_ocorrida > data_dev_prev
    conn.execute("""
        INSERT INTO multa (id_emprestimo, Atraso,valor, situacao)
        SELECT 
            e.id_emprestimo,
            CAST(julianday(COALESCE(e.data_dev_ocorrida, 'now')) - julianday(e.data_dev_prev) AS INTEGER) AS dias,
            ROUND((julianday(COALESCE(e.data_dev_ocorrida, 'now')) - julianday(e.data_dev_prev)) * ?, 2) AS valor,
            'Pendente'
        FROM emprestimo e
        WHERE 
            julianday(COALESCE(e.data_dev_ocorrida, 'now')) > julianday(e.data_dev_prev)
            AND CAST(julianday(COALESCE(e.data_dev_ocorrida, 'now')) - julianday(e.data_dev_prev) AS INTEGER) >= 1
            AND NOT EXISTS (
                SELECT 1 FROM multa m WHERE m.id_emprestimo = e.id_emprestimo
            )
    """, (TAXA_DIARIA,))

    # 2. Atualizar o valor das multas existentes cujo livro ainda não foi devolvido (ou foi devolvido hoje)
    conn.execute("""
        UPDATE multa
        SET 
            Atraso = (
                SELECT CAST(julianday(COALESCE(e.data_dev_ocorrida, 'now')) - julianday(e.data_dev_prev) AS INTEGER)
                FROM emprestimo e 
                WHERE e.id_emprestimo = multa.id_emprestimo
            ),
            valor = (
                SELECT ROUND(CAST(julianday(COALESCE(e.data_dev_ocorrida, 'now')) - julianday(e.data_dev_prev) AS INTEGER) * ?, 2)
                FROM emprestimo e 
                WHERE e.id_emprestimo = multa.id_emprestimo
            )
        WHERE LOWER(situacao) = 'pendente'
          AND EXISTS (
              SELECT 1 FROM emprestimo e 
              WHERE e.id_emprestimo = multa.id_emprestimo 
                AND e.data_dev_ocorrida IS NULL
          )
    """, (TAXA_DIARIA,))
    conn.commit()


@multas_bp.route('/multas')
def multas():
    # Taxa diária por atraso (ex: 0.50€ por dia)
    TAXA_DIARIA = 0.50

    # 1. Obter parâmetros da URL (query strings)
    search = request.args.get('q', '').strip()
    sort_by = request.args.get('sort', 'm.id_multa')
    order = request.args.get('dir', 'desc').lower()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    situacao = request.args.get('situacao', 'todos').strip()
    data_de = request.args.get('data_de', '').strip()
    data_ate = request.args.get('data_ate', '').strip()

    # 2. Validar colunas de ordenação (prevenção contra SQL Injection)
    allowed_columns = [
        'm.id_multa', 'm.id_emprestimo','r.nome', 'l.titulo', 'm.Atraso', 
        'valor', 'm.situacao'
    ]
    if sort_by not in allowed_columns:
        sort_by = 'm.id_multa'
    if order not in ['asc', 'desc']:
        order = 'desc'

    conn = get_db_connection()
    sincronizar_multas(conn)

    # 3. Construir filtro WHERE dinâmico
    conditions = []
    params = []

    if not session.get('is_admin'):
      conditions.append("e.id_requisitante = ?")
      params.append(session.get('user_id'))

    if search:
        conditions.append("(r.nome LIKE ? OR l.titulo LIKE ? OR CAST(m.id_multa AS TEXT) LIKE ? OR CAST(m.id_emprestimo AS TEXT) LIKE ?)")
        like_val = f"%{search}%"
        params.extend([like_val, like_val, like_val, like_val])

    if situacao and situacao != 'todos':
        conditions.append("LOWER(m.situacao) = ?")
        params.append(situacao.lower())

    if data_de:
        conditions.append("DATE(e.data_dev_prev) >= ?")
        params.append(data_de)

    if data_ate:
        conditions.append("DATE(e.data_dev_prev) <= ?")
        params.append(data_ate)

    where_clause = ""
    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    # 4. Contar total de registos filtrados para a paginação
    total_items = conn.execute(
        f"""
        SELECT COUNT(*)
        FROM multa m
        JOIN emprestimo e ON m.id_emprestimo = e.id_emprestimo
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

    # 5. Buscar os registos e calcular o valor a pagar por cada dia de atraso
    # Usa data_dev_ocorrida se já foi devolvido, ou a data atual ('now') se ainda está em atraso
    query = f"""
        SELECT 
            m.id_multa,
            m.id_emprestimo,
            m.Atraso,
            m.valor,
            CAST(MAX(0, julianday(COALESCE(e.data_dev_ocorrida, 'now')) - julianday(e.data_dev_prev)) AS INTEGER) AS dias_atraso,
            ROUND(MAX(0, julianday(COALESCE(e.data_dev_ocorrida, 'now')) - julianday(e.data_dev_prev)) * ?, 2) AS valor_a_pagar,
            m.situacao
        FROM multa m
        JOIN emprestimo e ON m.id_emprestimo = e.id_emprestimo
        JOIN requisitante r ON e.id_requisitante = r.id_requisitante
        JOIN exemplares_livro ex ON e.id_copia_livro = ex.id_copia_livro
        JOIN livro l ON ex.id_livro = l.id_livro
        {where_clause}
        ORDER BY {sort_by} {order.upper()}
        LIMIT ? OFFSET ?
    """

    # Nota: TAXA_DIARIA entra como primeiro parâmetro por aparecer no SELECT antes do WHERE
    multas_lista = conn.execute(query, [TAXA_DIARIA] + params + [per_page, offset]).fetchall()
    conn.close()

    # 6. Calcular índices para o rodapé
    start_idx = offset + 1 if total_items > 0 else 0
    end_idx = min(offset + per_page, total_items)

    return render_template(
        'consultas/multas.html',
        multas=multas_lista,
        search=search,
        situacao=situacao,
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