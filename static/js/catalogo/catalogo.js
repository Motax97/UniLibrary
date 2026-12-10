const categorySelect = document.getElementById('category-select');
const subcategorySelect = document.getElementById('subcategory-select');
const subOptions = Array.from(subcategorySelect.options);

function filterSubcategories() {
    const selectedCat = categorySelect.value;
    subcategorySelect.disabled = !selectedCat;

    subOptions.forEach(option => {
        if (!option.value) return; // Mantém "Todas as subcategorias"
        const matches = option.dataset.parent === selectedCat;
        option.hidden = !matches;
    });

    // Limpa a seleção se a subcategoria atual não pertencer à nova categoria
    const currentSub = subcategorySelect.selectedOptions[0];
    if (currentSub && currentSub.hidden) {
        subcategorySelect.value = "";
    }
}

categorySelect.addEventListener('change', filterSubcategories);
// Executa ao carregar a página para manter o estado correto após filtrar
filterSubcategories();
