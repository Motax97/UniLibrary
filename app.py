from flask import Flask, render_template, session 
import sqlite3, os

from db import get_db_connection
from extensions import limiter, mail
from routes.catalogo import catalogo_bp
from routes.feedbacks import feedback_bp
from routes.pagamentos import pagamentos_bp
from routes.dashboard import dashboard_bp
from routes.multas import multas_bp,sincronizar_multas
from routes.emprestimos import emprestimos_bp
from routes.admin import admin_bp
from routes.autenticacao import auth_bp
from routes.notificacoes import notiff_bp
from routes.perfil import perfil_bp


app = Flask(__name__)

app.register_blueprint(catalogo_bp)
app.register_blueprint(feedback_bp)
app.register_blueprint(pagamentos_bp)
app.register_blueprint(dashboard_bp)
app.register_blueprint(multas_bp)
app.register_blueprint(emprestimos_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(notiff_bp)
app.register_blueprint(perfil_bp)

app.secret_key = 'chave_secreta_super_segura_alterar_em_producao'
app.config['MAIL_SERVER'] = 'smtp.mail.yahoo.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_SSL'] = True
app.config['MAIL_USE_TLS'] = False
app.config['MAIL_USERNAME'] = 'o_seu_email@yahoo.com'
app.config['MAIL_PASSWORD'] = 'palavra_passe_de_aplicacao_yahoo'
app.config['MAIL_DEFAULT_SENDER'] = ('BiblioTech', 'o_seu_email@yahoo.com')


app.config['UPLOAD_FOLDER_PERFIS'] = 'static/uploads/perfis'
app.config['UPLOAD_FOLDER_CAPAS'] = 'static/uploads/capas'

os.makedirs(app.config['UPLOAD_FOLDER_PERFIS'], exist_ok=True)
os.makedirs(app.config['UPLOAD_FOLDER_CAPAS'], exist_ok=True)

mail.init_app(app)
limiter.init_app(app)

@app.context_processor
def inject_notificacoes():
    if 'user_id' in session:
        conn = get_db_connection()

        sincronizar_multas(conn)
        
        nao_lidas = conn.execute('''
            SELECT COUNT(*) FROM notificacao 
            WHERE id_requisitante = ? AND lida = 0
        ''', (session['user_id'],)).fetchone()[0]
        conn.close()
        return dict(notif_nao_lidas=nao_lidas)
    return dict(notif_nao_lidas=0)

@app.context_processor
def inject_user():
    user = None
    if 'user_id' in session:
        conn = sqlite3.connect('biblioteca.db')
        # Permite aceder às colunas pelo nome (ex: user['nome']) nos templates
        conn.row_factory = sqlite3.Row 
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM requisitante WHERE id_requisitante = ?", (session['user_id'],))
        user = cursor.fetchone()
        conn.close()
        
    return dict(user=user)

@app.route('/')
def index():
    return render_template('index.html')
#-----------------------------------------------------------------------------------------------

if __name__ == '__main__':
    app.run(debug=True)
