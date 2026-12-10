from flask import Blueprint,session,request,render_template
from db import get_db_connection
import math

catalogo_bp = Blueprint("catalogo", __name__, url_prefix="/catalogo")

@catalogo_bp.route('/catalogo')
def catalogo():
    if 'user_id' not in session:
        flash('Precisa de iniciar sessão para aceder ao catálogo.', 'error')
        return redirect(url_for('login'))

    # Parâmetros de pesquisa, filtro e paginação
    search = request.args.get('search', '').strip()
    category = request.args.get('category', '').strip()
    subcategory = request.args.get('subcategory','').strip()
    available_only = request.args.get('available', '')
    page = request.args.get('page', 1, type=int)
    per_page = 10  # Livros por página

    conn = get_db_connection()

    # 1. Obter lista de categorias para o dropdown (tabela categoria)
    categories_rows = conn.execute('''
    SELECT id_categoria, nome 
    FROM categoria 
    WHERE id_categoria_pai IS NULL 
    ORDER BY nome ASC
''').fetchall()
    categories = [row['nome'] for row in categories_rows]

# Obter subcategorias associadas ao nome da categoria pai
    subcatgories_rows = conn.execute('''
    SELECT sub.nome AS nome, pai.nome AS categoria_pai
    FROM categoria sub
    JOIN categoria pai ON sub.id_categoria_pai = pai.id_categoria
    ORDER BY sub.nome ASC
''').fetchall()
    subcatgories = [dict(row) for row in subcatgories_rows]
    # 2. Construção dinâmica da query SQL com os JOINs do diagrama
    base_joins = """
        FROM livro l
        LEFT JOIN editora e ON l.id_editora = e.id_editora
        LEFT JOIN livro_autor la ON l.id_livro = la.id_livro
        LEFT JOIN autor a ON la.id_autor = a.id_autor
        LEFT JOIN livro_categoria lc ON l.id_livro = lc.id_livro
        LEFT JOIN categoria c ON lc.id_categoria = c.id_categoria
        LEFT JOIN categoria cp ON c.id_categoria_pai = cp.id_categoria
    """

    conditions = []
    params = []

    # Filtro de pesquisa por título do livro ou nome do autor
    if search:
        conditions.append('(l.titulo LIKE ? OR a.nome LIKE ?)')
        params.extend([f'%{search}%', f'%{search}%'])
    
    # Filtro por categoria (aceita tanto a categoria direta como a categoria pai)
    if category:
        conditions.append('c.id_categoria = ? OR cp.nome = ?')
        params.extend([category,category])
    
    if subcategory:
       conditions.append('c.nome = ?')
       params.append(subcategory)

    # Filtro de disponibilidade (verifica se existe pelo menos 1 exemplar disponível na tabela exemplares_livro)
    if available_only:
        conditions.append("""
            EXISTS (
                SELECT 1 as disponivel FROM exemplares_livro ex 
                WHERE ex.id_livro = l.id_livro 
                AND ex.estado = 'disponivel'
            )
        """)
    
    where_clause = ' WHERE ' + ' AND '.join(conditions) if conditions else ''

    # 3. Contar total de livros únicos filtrados para paginação
    count_query = f'SELECT COUNT(DISTINCT l.id_livro) {base_joins} {where_clause}'
    total_books = conn.execute(count_query, params).fetchone()[0]
    total_pages = math.ceil(total_books / per_page) if total_books > 0 else 1

    # Garantir que a página atual está dentro dos limites
    page = max(1, min(page, total_pages))
    offset = (page - 1) * per_page

    # 4. Query principal: exibe titulo, autor, editora, categoria, subcategoria, ano e capa
    query = f"""
        SELECT 
            l.id_livro,
            l.titulo,
            GROUP_CONCAT(DISTINCT a.nome) AS autor,
            e.nome AS editora,
            GROUP_CONCAT(DISTINCT COALESCE(cp.nome, c.nome)) AS categoria,
            GROUP_CONCAT(DISTINCT CASE WHEN c.id_categoria_pai IS NOT NULL THEN c.nome END) AS subcategoria,
            l.ano,
            l.capa,
            (
        SELECT COUNT(*)
        FROM exemplares_livro ex
        WHERE ex.id_livro = l.id_livro AND ex.estado = 'disponivel'
        ) AS copias_disponiveis,
        EXISTS (
        SELECT 1 FROM exemplares_livro ex 
        WHERE ex.id_livro = l.id_livro AND ex.estado = 'disponivel'
    ) AS disponivel
        {base_joins}
        {where_clause}
        GROUP BY l.id_livro
        ORDER BY l.titulo ASC
        LIMIT ? OFFSET ?
    """
    books = conn.execute(query, params + [per_page, offset]).fetchall()
    conn.close()

    return render_template(
        'consultas/catalogo.html',
        books=books,
        categories=categories,
        subcatgories=subcatgories,
        total_pages=total_pages,
        total_books=total_books,
        page=page
    )

