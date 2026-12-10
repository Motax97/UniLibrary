import sqlite3

conn = sqlite3.connect('biblioteca.db')
cursor = conn.cursor()
cursor.execute("PRAGMA foreign_keys = ON;")

cursor.execute("""
        CREATE TABLE IF NOT EXISTS Pais (
            id_pais INTEGER PRIMARY KEY AUTOINCREMENT,
            pais TEXT NOT NULL
        );
    """)

    # 2. Tabela categoria (com autorrelacionamento para subcategorias)
cursor.execute("""
        CREATE TABLE IF NOT EXISTS categoria (
            id_categoria INTEGER PRIMARY KEY AUTOINCREMENT,
            id_categoria_pai INTEGER,
            nome TEXT NOT NULL,
            FOREIGN KEY (id_categoria_pai) REFERENCES categoria(id_categoria)
        );
    """)

    # 3. Tabela editora
cursor.execute("""
        CREATE TABLE IF NOT EXISTS editora (
            id_editora INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            morada TEXT,
            telemovel TEXT,
            email TEXT
        );
    """)

    # 4. Tabela autor
cursor.execute("""
        CREATE TABLE IF NOT EXISTS autor (
            id_autor INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            id_pais INTEGER,
            FOREIGN KEY (id_pais) REFERENCES Pais(id_pais)
        );
    """)

    # 5. Tabela livro
cursor.execute("""
        CREATE TABLE IF NOT EXISTS livro (
            id_livro INTEGER PRIMARY KEY AUTOINCREMENT,
            id_categoria INTEGER,
            id_editora INTEGER,
            titulo TEXT NOT NULL,
            isbn TEXT,
            ano TEXT,
            capa TEXT,
            FOREIGN KEY (id_categoria) REFERENCES categoria(id_categoria),
            FOREIGN KEY (id_editora) REFERENCES editora(id_editora)
        );
    """)

    # 6. Tabela livro_autor (relação N:N entre livro e autor)
cursor.execute("""
        CREATE TABLE IF NOT EXISTS livro_autor (
            id_livro_autor INTEGER PRIMARY KEY AUTOINCREMENT,
            id_autor INTEGER NOT NULL,
            id_livro INTEGER NOT NULL,
            FOREIGN KEY (id_autor) REFERENCES autor(id_autor),
            FOREIGN KEY (id_livro) REFERENCES livro(id_livro)
        );
    """)

    # 7. Tabela exemplares_livro
cursor.execute("""
        CREATE TABLE IF NOT EXISTS exemplares_livro (
            id_copia_livro INTEGER PRIMARY KEY AUTOINCREMENT,
            id_livro INTEGER NOT NULL,
            estado TEXT NOT NULL,
            numero_exemplar INTEGER,
            FOREIGN KEY (id_livro) REFERENCES livro(id_livro)
        );
    """)

    # 8. Tabela requisitante
cursor.execute("""
        CREATE TABLE IF NOT EXISTS requisitante (
            id_requisitante INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            telemovel TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            curso TEXT,
            vinculo TEXT NOT NULL
        );
    """)

    # 9. Tabela emprestimo
cursor.execute("""
        CREATE TABLE IF NOT EXISTS emprestimo (
            id_emprestimo INTEGER PRIMARY KEY AUTOINCREMENT,
            id_requisitante INTEGER NOT NULL,
            id_copia_livro INTEGER NOT NULL,
            data_requisicao TEXT NOT NULL,
            data_dev_prev TEXT NOT NULL,
            data_dev_ocorrida TEXT,
            FOREIGN KEY (id_requisitante) REFERENCES requisitante(id_requisitante),
            FOREIGN KEY (id_copia_livro) REFERENCES exemplares_livro(id_copia_livro)
        );
    """)

    # 10. Tabela multa
cursor.execute("""
        CREATE TABLE IF NOT EXISTS multa (
            id_multa INTEGER PRIMARY KEY AUTOINCREMENT,
            id_emprestimo INTEGER NOT NULL,
            valor REAL NOT NULL,
            situacao TEXT NOT NULL,
            FOREIGN KEY (id_emprestimo) REFERENCES emprestimo(id_emprestimo)
        );
    """)

    # 11. Tabela Pagamento
cursor.execute("""
        CREATE TABLE IF NOT EXISTS Pagamento (
            id_pagamento INTEGER PRIMARY KEY AUTOINCREMENT,
            id_multa INTEGER NOT NULL,
            valor_pago REAL NOT NULL,
            data TEXT NOT NULL,
            metodo TEXT NOT NULL,
            referencia_transacao INTEGER,
            FOREIGN KEY (id_multa) REFERENCES multa(id_multa)
        );
    """)



cursor.execute('SELECT COUNT(*) FROM livro')
if cursor.fetchone()[0] == 0:
    # Estrutura: (titulo, autor, categoria, ano, isbn, edicao, qtd_exemplares, estado_inicial)
    livros_exemplo = [
        ('Os Maias', 'Eça de Queirós', 'Clássico', '1888', '978-9720049575', '1ª Edição', 2, 'Disponível'),
        ('Memorial do Convento', 'José Saramago', 'Romance Histórico', '1982', '978-9720046710', '1ª Edição', 1, 'Disponível'),
        ('Ensaio sobre a Cegueira', 'José Saramago', 'Ficção', '1995', '978-9720046758', '2ª Edição', 1, 'Indisponível'),
        ('Mensagem', 'Fernando Pessoa', 'Poesia', '1934', '978-9720049643', '1ª Edição', 3, 'Disponível'),
        ('1984', 'George Orwell', 'Ficção Científica', '1949', '978-9726081890', '1ª Edição', 2, 'Disponível'),
        ('O Principezinho', 'Antoine de Saint-Exupéry', 'Infantil', '1943', '978-9722334709', '1ª Edição', 2, 'Disponível'),
        ('Dom Casmurro', 'Machado de Assis', 'Clássico', '1899', '978-9720049704', '1ª Edição', 1, 'Disponível'),
        ('A Cidade e as Serras', 'Eça de Queirós', 'Clássico', '1901', '978-9720049582', '1ª Edição', 1, 'Indisponível'),
        ('Duna', 'Frank Herbert', 'Ficção Científica', '1965', '978-9897732997', '1ª Edição', 2, 'Disponível'),
        ('O Senhor dos Anéis', 'J.R.R. Tolkien', 'Fantasia', '1954', '978-9721041028', '1ª Edição', 3, 'Disponível'),
        ('Cem Anos de Solidão', 'Gabriel García Márquez', 'Ficção', '1967', '978-9722067164', '1ª Edição', 1, 'Disponível'),
        ('Crime e Castigo', 'Fiódor Dostoiévski', 'Clássico', '1866', '978-9722345613', '1ª Edição', 2, 'Disponível')
    ]

    for titulo, nome_autor, nome_cat, ano, isbn, edicao, qtd_exemplares, estado in livros_exemplo:
        # 1. Obter ou inserir Categoria
        cursor.execute('SELECT id_categoria FROM categoria WHERE nome = ?', (nome_cat,))
        cat = cursor.fetchone()
        if cat:
            id_categoria = cat[0]
        else:
            cursor.execute('INSERT INTO categoria (nome) VALUES (?)', (nome_cat,))
            id_categoria = cursor.lastrowid

        # 2. Obter ou inserir Autor
        cursor.execute('SELECT id_autor FROM autor WHERE nome = ?', (nome_autor,))
        aut = cursor.fetchone()
        if aut:
            id_autor = aut[0]
        else:
            cursor.execute('INSERT INTO autor (nome) VALUES (?)', (nome_autor,))
            id_autor = cursor.lastrowid

        # 3. Inserir o Livro (id_editora fica NULL por agora)
        cursor.execute('''
            INSERT INTO livro (id_categoria, id_editora, titulo, isbn, ano, edicao)
            VALUES (?, NULL, ?, ?, ?, ?)
        ''', (id_categoria, titulo, isbn, ano, edicao))
        id_livro = cursor.lastrowid

        # 4. Associar Autor ao Livro (tabela N:N)
        cursor.execute('''
            INSERT INTO livro_autor (id_autor, id_livro)
            VALUES (?, ?)
        ''', (id_autor, id_livro))

        # 5. Criar os Exemplares físicos do livro
        for num in range(1, qtd_exemplares + 1):
            cursor.execute('''
                INSERT INTO exemplares_livro (id_livro, estado, numero_exemplar)
                VALUES (?, ?, ?)
            ''', (id_livro, estado, num))

conn.commit()
conn.close()
print("Base de dados inicializada com sucesso!")
