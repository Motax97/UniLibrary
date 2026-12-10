    const selectLivro = document.getElementById('filtroLivro');
    const imgHistograma = document.getElementById('imgHistograma');

    selectLivro.addEventListener('change', function() {
        const livroSelecionado = this.value;
        
        // Pede ao Python apenas o gráfico do livro escolhido
        fetch(`/api/grafico-livro/${livroSelecionado}`)
            .then(response => response.json())
            .then(data => {
                if (data.imagem) {
                    imgHistograma.src = "data:image/png;base64," + data.imagem;
                }
            })
            .catch(error => console.error('Erro ao carregar o gráfico:', error));
    });