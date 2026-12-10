from flask import Blueprint,session,request,render_template,flash,redirect,url_for,jsonify
from db import get_db_connection,sqlite3
import math

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")



@admin_bp.route('/livros')
def admin_livros():

    user_id = session['user_id']
    # 1. Obter parâmetros da URL (Query Strings)
    search = request.args.get('q', '').strip()
    categoria = request.args.get('categoria', 'todas').strip()
    subcategoria = request.args.get('subcategoria','todas').strip()
    sort_by = request.args.get('sort', 'id_livro')
    order = request.args.get('dir', 'asc').lower()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    # 2. Validar colunas de ordenação (prevenção contra SQL Injection)
    colunas_validas = {
        'id_livro': 'l.id_livro',
        'titulo': 'l.titulo',
        'categoria': 'cp.nome',
        'subcategoria': 'c.nome',
        'ano': 'l.ano' # Ajuste para o nome exato da coluna na sua BD
    }
    coluna_ordenacao = colunas_validas.get(sort_by, 'l.id_livro')
    direcao_ordenacao = 'DESC' if order == 'desc' else 'ASC'

    # 3. Construir filtros dinâmicos (WHERE)
    condicoes = ["1=1"]
    parametros = []

    if search:
        search_clean = search.lstrip('#')
        condicoes.append("(CAST(l.id_livro AS TEXT) LIKE ? OR l.titulo LIKE ? OR c.nome LIKE ?)")
        termo = f"%{search_clean}%"
        parametros.extend([termo, termo, termo])

    if categoria and categoria != 'todas':
        condicoes.append("cp.nome = ?")
        parametros.append(categoria)
    
    if subcategoria and subcategoria != 'todas':
       condicoes.append('c.nome = ?')
       parametros.append(subcategoria)

    where_clause = " AND ".join(condicoes)

    conn = get_db_connection()

   # 4. Obter lista de categorias distintas para preencher o select
    categories_rows = conn.execute("SELECT id_categoria, nome FROM categoria WHERE id_categoria_pai IS NULL ORDER BY id_categoria ASC").fetchall()
    categorias_disponiveis = [row['nome'] for row in categories_rows]

# Buscar apenas as subcategorias da categoria selecionada
    subcategorias_disponiveis = []
    if categoria and categoria != 'todas':
     subcategories_rows = conn.execute("""
        SELECT sub.nome 
        FROM categoria sub
        JOIN categoria pai ON sub.id_categoria_pai = pai.id_categoria
        WHERE pai.nome = ?
        ORDER BY sub.id_categoria ASC
     """, (categoria,)).fetchall()
     subcategorias_disponiveis = [row['nome'] for row in subcategories_rows]

    # 5. Contar total de registos filtrados (com JOIN para suportar filtros por categoria)
    query_count = f"""
        SELECT COUNT(*) AS total 
        FROM livro l
        LEFT JOIN Categoria c ON l.id_categoria = c.id_categoria
        LEFT JOIN categoria cp ON c.id_categoria_pai = cp.id_categoria
        WHERE {where_clause}
    """
    total_registos = conn.execute(query_count, parametros).fetchone()[0]
    total_pages = (total_registos + per_page - 1) // per_page

    # 6. Consultar os livros com o nome da categoria, ordenação e paginação
    offset = (page - 1) * per_page

    start_idx = offset + 1 if total_registos > 0 else 0
    end_idx = min(offset + per_page, total_registos)
    query_livros = f"""
        SELECT l.*, cp.nome AS categoria,c.nome AS subcategoria
        FROM livro l
        LEFT JOIN Categoria c ON l.id_categoria = c.id_categoria
        LEFT JOIN Categoria cp ON c.id_categoria_pai = cp.id_categoria
        WHERE {where_clause}
        ORDER BY {coluna_ordenacao} {direcao_ordenacao}
        LIMIT ? OFFSET ?
    """
    livros = conn.execute(query_livros, parametros + [per_page, offset]).fetchall()
    conn.close()

    return render_template(
        'admin/livros.html',
        livros=livros,
        categorias=categorias_disponiveis,
        subcategorias=subcategorias_disponiveis,
        search=search,
        categoria_selecionada=categoria,
        subcategoria_selecionada=subcategoria,
        sort_by=sort_by,
        order=order,
        page=page,
        per_page=per_page,
        total_pages=total_pages,
        total_registos=total_registos,
        start_idx=start_idx,
        end_idx=end_idx
    )

@admin_bp.route('/utilizadores')
def admin_utilizadores():
    # 1. Obter parâmetros da URL (Query Strings)
    search = request.args.get('q', '').strip()
    sort_by = request.args.get('sort', 'id_requisitante')
    order = request.args.get('dir', 'asc').lower()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    # 2. Validar colunas de ordenação (Prevenção contra SQL Injection)
    allowed_columns = ['id_requisitante', 'nome', 'email', 'telemovel']
    if sort_by not in allowed_columns:
        sort_by = 'id_requisitante'
    if order not in ['asc', 'desc']:
        order = 'asc'

    conn = get_db_connection()

    # 3. Construir filtro WHERE (Nome, ID ou Email)
    where_clause = ""
    params = []
    if search:
        where_clause = "WHERE nome LIKE ? OR email LIKE ? OR CAST(id_requisitante AS TEXT) LIKE ?"
        like_val = f"%{search}%"
        params = [like_val, like_val, like_val]

    # 4. Contar total de registos filtrados para a paginação
    total_items = conn.execute(
        f"SELECT COUNT(*) FROM requisitante {where_clause}", 
        params
    ).fetchone()[0]

    total_pages = max(1, math.ceil(total_items / per_page))
    page = max(1, min(page, total_pages))
    offset = (page - 1) * per_page

    # 5. Buscar apenas os registos da página atual ordenados
    query = f"""
        SELECT * FROM requisitante 
        {where_clause} 
        ORDER BY {sort_by} {order.upper()} 
        LIMIT ? OFFSET ?
    """
    utilizadores = conn.execute(query, params + [per_page, offset]).fetchall()
    conn.close()

    # Calcular índices para o rodapé ("A mostrar X a Y de Z")
    start_idx = offset + 1 if total_items > 0 else 0
    end_idx = min(offset + per_page, total_items)

    return render_template(
        'admin/utilizadores.html',
        utilizadores=utilizadores,
        search=search,
        sort_by=sort_by,
        order=order,
        page=page,
        per_page=per_page,
        total_items=total_items,
        total_pages=total_pages,
        start_idx=start_idx,
        end_idx=end_idx
    )


@admin_bp.route('/admin/livros/<int:id_livro>/copias')
def obter_copias_livro(id_livro):
    conn = get_db_connection()
    
    # Parâmetros recebidos via URL (com valores por defeito)
    pagina = request.args.get('pagina', 1, type=int)
    por_pagina = request.args.get('por_pagina', 5, type=int)
    filtro = request.args.get('filtro', '', type=str).strip()
    ordenar_por = request.args.get('ordenar_por', 'id_copia_livro', type=str)
    direcao = request.args.get('direcao', 'asc', type=str).lower()

    # Lista branca de colunas permitidas para evitar SQL Injection
    colunas_validas = {
        'id_copia_livro': 'e.id_copia_livro',
        'estado': 'e.estado',
        'numero_exemplar': 'e.numero_exemplar',
        'emprestado': 'emprestado' # Ajusta para o nome real da tua coluna
    }
    coluna_sql = colunas_validas.get(ordenar_por, 'e.id_copia_livro')
    direcao_sql = 'DESC' if direcao == 'desc' else 'ASC'

    # Construção dinâmica do filtro WHERE
    query_base = """
        FROM exemplares_livro e
        LEFT JOIN emprestimo emp 
        ON e.id_copia_livro = emp.id_copia_livro 
        AND emp.data_dev_ocorrida IS NULL
        WHERE e.id_livro = ?
    """
    params = [id_livro]

    if filtro:
        query_base += " AND (e.numero_exemplar LIKE ? OR e.estado LIKE ? OR CAST(e.id_copia_livro AS TEXT) LIKE ?)"
        termo = f"%{filtro}%"
        params.extend([termo, termo, termo])

    # 1. Contar o total de registos para calcular as páginas
    total_registos = conn.execute(f"SELECT COUNT(*) {query_base}", params).fetchone()[0]
    total_paginas = max(1, math.ceil(total_registos / por_pagina))
    offset = (pagina - 1) * por_pagina

    # 2. Procurar os registos da página atual ordenados
    query_dados = f"""
        SELECT e.id_copia_livro, e.estado, e.numero_exemplar,  CASE WHEN emp.id_emprestimo IS NOT NULL THEN 1 ELSE 0 END AS emprestado
        {query_base}
        ORDER BY {coluna_sql} {direcao_sql}
        LIMIT ? OFFSET ?
    """
    copias = conn.execute(query_dados, params + [por_pagina, offset]).fetchall()

    return jsonify({
        'dados': [dict(row) for row in copias],
        'pagina_atual': pagina,
        'total_paginas': total_paginas,
        'total_registos': total_registos
    })
