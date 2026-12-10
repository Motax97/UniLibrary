from flask import Blueprint,session,request,render_template,flash,redirect,url_for
from db import get_db_connection,sqlite3
import matplotlib.pyplot as plt
import io,base64,matplotlib
matplotlib.use('Agg')

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


def gerar_imagem_base64(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format='png', bbox_inches='tight', transparent=True)
    buf.seek(0)
    img_base64 = base64.b64encode(buf.getvalue()).decode('utf-8')
    plt.close(fig) # Liberta a memória imediatamente
    return img_base64


@dashboard_bp.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session.get('is_admin'):
        conn = get_db_connection()
        stats = {
            'total_livros': conn.execute('SELECT COUNT(*) FROM livro').fetchone()[0],
            'total_utilizadores': conn.execute('SELECT COUNT(*) FROM requisitante').fetchone()[0],
            'emprestimos_ativos': conn.execute("SELECT COUNT(*) FROM emprestimo WHERE estado = 'Ativo'").fetchone()[0],
            'multas_pendentes':conn.execute("SELECT COUNT(*) FROM multa").fetchone()[0]
            # Podes adicionar aqui a consulta para 'multas_pendentes' se necessário
        }

        melhor_livro = conn.execute("""
            SELECT l.titulo, ROUND(AVG(f.classificacao), 1) as media 
            FROM livro l JOIN feedback f ON l.id_livro = f.id_livro 
            GROUP BY l.id_livro ORDER BY media DESC LIMIT 1;
        """).fetchone()

        pior_livro = conn.execute("""
            SELECT l.titulo, ROUND(AVG(f.classificacao), 1) as media 
            FROM livro l JOIN feedback f ON l.id_livro = f.id_livro 
            GROUP BY l.id_livro ORDER BY media ASC LIMIT 1;
        """).fetchone()


        stats['melhor_livro'] = (
        f"{melhor_livro['titulo']} ({melhor_livro['media']}★)"
        if melhor_livro
        else 'Sem dados'
        )

        stats['pior_livro'] = (
        f"{pior_livro['titulo']} ({pior_livro['media']}★)"
        if pior_livro
        else 'Sem dados'
        )

        global_rows = conn.execute(
        'SELECT classificacao, COUNT(*) as qtd FROM feedback GROUP BY classificacao'
        ).fetchall()
        dist_global = [0, 0, 0, 0, 0]  # Índices 0 a 4 representam notas 1 a 5
        for r in global_rows:
         if 1 <= r['classificacao'] <= 5:
          dist_global[int(r['classificacao']) - 1] = r['qtd']
       

        fig_hist, ax_hist = plt.subplots(figsize=(5, 3))
        ax_hist.bar(['1 ★', '2 ★', '3 ★', '4 ★', '5 ★'], dist_global, color='#4e73df')
        ax_hist.set_ylabel('Quantidade')
        ax_hist.spines['top'].set_visible(False)
        ax_hist.spines['right'].set_visible(False)
        grafico_hist_url = gerar_imagem_base64(fig_hist)
        plt.close(fig_hist) # Importante fechar para libertar RAM!

        livros = conn.execute('SELECT id_livro, titulo FROM livro').fetchall()
        
    # 4. Dados para o Gráfico Circular (Estado dos Empréstimos)
        estados_rows = conn.execute(
        'SELECT estado, COUNT(*) as qtd FROM emprestimo GROUP BY estado'
        ).fetchall()
        pie_labels = [r['estado'].capitalize() for r in estados_rows]
        pie_data = [r['qtd'] for r in estados_rows]

        # Gerar Gráfico Circular
        fig_pie, ax_pie = plt.subplots(figsize=(4, 3))
        if pie_data:
            ax_pie.pie(pie_data, labels=pie_labels, autopct='%1.1f%%', startangle=90)
        else:
            ax_pie.text(0.5, 0.5, 'Sem dados', ha='center', va='center')
        grafico_pie_url = gerar_imagem_base64(fig_pie)

        conn.close()
        return render_template('consultas/dashboard.html', stats=stats, livros=livros,grafico_hist=grafico_hist_url,
            grafico_pie=grafico_pie_url)
    else:
        # Envia stats vazio para o template não dar erro de variável indefinida
        return render_template('consultas/dashboard.html', stats={})


@dashboard_bp.route('/api/grafico-livro/<livro_id>')
def grafico_livro(livro_id):
    conn = get_db_connection()
    
    if livro_id == 'global':
        rows = conn.execute(
            'SELECT classificacao, COUNT(*) as qtd FROM feedback GROUP BY classificacao'
        ).fetchall()
    else:
        rows = conn.execute(
            'SELECT classificacao, COUNT(*) as qtd FROM feedback WHERE id_livro = ? GROUP BY classificacao',
            (livro_id,)
        ).fetchall()
        
    conn.close()

    counts = [0, 0, 0, 0, 0]
    for r in rows:
        if 1 <= r['classificacao'] <= 5:
            counts[int(r['classificacao']) - 1] = r['qtd']

    fig, ax = plt.subplots(figsize=(5, 3))
    ax.bar(['1 ★', '2 ★', '3 ★', '4 ★', '5 ★'], counts, color='#4e73df')
    ax.set_ylabel('Quantidade')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    
    img_base64 = gerar_imagem_base64(fig)
    plt.close(fig) # Fundamental para evitar fugas de memória
    
    return {'imagem': img_base64}
