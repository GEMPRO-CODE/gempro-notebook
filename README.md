# gempro-notebook
Materiais impressos para a maratona de programação.

`gempro.pdf` contém os templates mais importantes para estágios mais avançados da ICPC.
`gempro-extended.pdf` contém todos os templates importantes, especialmente para a primeira fase da maratona.

## Compilação

Execute `bash build.sh` na raiz para gerar os dois PDFs, ou use `bash build.sh core`
e `bash build.sh extended` para compilar apenas uma versão. São necessários
LaTeX com minted, Python 3, `cpp` e Clang com libc++.

O script prepara os snippets uma única vez em `out/prepared/`, reutilizando
`out/template-cache/`, e executa duas passagens de LaTeX por versão. Mantenha
`out/` entre compilações para aproveitar os caches dos snippets e do minted.
Alterações no conteúdo dos snippets invalidam seu cache automaticamente; após
alterar a lógica de geração em `scripts/prepare.py`, remova `out/template-cache/`
para regenerar os resultados. A compilação direta com `pdflatex` continua
funcionando, mas prepara cada snippet separadamente e é mais lenta.

A preparação usa até quatro processos de compilação simultâneos para acelerar
compilações sem cache. Ajuste com `GEMPRO_JOBS=2 bash build.sh` em máquinas com
pouca memória, ou `GEMPRO_JOBS=8 bash build.sh` para experimentar mais paralelismo.
Use `GEMPRO_JOBS=1 bash build.sh` para execução sequencial. Também é possível
preparar apenas os snippets com `python3 scripts/prepare.py --all --jobs 4`.

Execute `python3 -m unittest discover -s tests` para testar a preparação em lote
e a reutilização do cache.

## CLI de templates

Requer Python 3.10+ e `fzf` para a busca interativa. Para copiar, instale
`wl-clipboard` no Wayland ou `xclip`/`xsel` no X11. No macOS, usa `pbcopy`;
no WSL, `clip.exe`. Não precisa de LaTeX nem de compilador C++.

Instale a partir deste checkout:

```bash
pipx install .
gempro-notebook sync --source .
gempro-notebook
```

`gempro-notebook` abre uma busca fuzzy por caminho e título, com prévia do código.
Por padrão, a CLI usa a edição compacta. Use `-e` ou `--extended` para a edição
estendida, antes ou depois de `pick`, `list`, `show` ou `copy`. Uma única sincronização
prepara as duas edições para uso offline. Ao atualizar uma instalação antiga,
execute `gempro-notebook sync --source .` neste checkout para recriar o índice.

**Enter** copia o template selecionado; **Esc** cancela. Também é possível
iniciar com uma busca ou acessar diretamente um template:

```bash
gempro-notebook -e
gempro-notebook copy -e lis-3d
gempro-notebook pick "xor basis"
gempro-notebook list "segtree"
gempro-notebook copy strings/hashing.cpp
gempro-notebook show hashing
gempro-notebook pick --stdout >> sol.cpp
```

Os templates ficam em `~/.gempro/templates/`, separados por categoria.
A busca e a cópia funcionam offline. Para atualizar a partir da branch `main`
no GitHub, execute `gempro-notebook sync`; use `gempro-notebook sync --ref TAG_OU_COMMIT` para
fixar outra revisão, ou `gempro-notebook sync --source /caminho/do/repo` para sincronizar
alterações locais. O comando inclui as duas edições, extrai o código entre
os marcadores dos snippets e preserva arquivos literais como `.bashrc` e
as extensões GNU. Assim como no notebook, includes, aliases e dependências
externos aos marcadores precisam estar presentes na solução.

O sync remove entradas antigas que ele gerencia e preserva arquivos extras.
Se um template foi editado no cache, a atualização é interrompida antes de
alterar arquivos; `--force` permite sobrescrever essas edições. O catálogo
fica em `index.json` dentro do diretório de templates.

Para usar `.gempro/templates` no projeto em vez do diretório pessoal, passe
`--templates-dir` **antes do subcomando**, em cada chamada:

```bash
gempro-notebook --templates-dir .gempro/templates sync --source .
gempro-notebook --templates-dir .gempro/templates pick
```

Sem instalar, substitua `gempro-notebook` por `python3 gempro_cli.py`. Testes da CLI:
`python3 -m unittest discover -s tests -p test_cli.py -v`.
