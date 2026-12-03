# satnop — Catálogo Interativo de Pontas

Catálogo interativo do Grupo Feromax: pontas, bits, ponteiras, soquetes, adaptadores, engates, reduções, juntas, extensões e ferramentas manuais. Os dados vêm do *Catálogo de Produtos Feromax 2023*, seções 01 a 09.

- **3.213 referências em 138 famílias**, separadas em 8 seções (Pontas e Bits, Ponteiras Canhão, Adaptadores, Soquetes, Engates Rápidos, Redução e Junta, Extensões, Ferramentas Manuais), com filtros por perfil, encaixe, medida, comprimento e parafuso do cliente. A busca procura em todo o catálogo.
- **Desenho técnico em CAD** para cada família. O desenho foi tirado do modelo 3D da medida principal da família, e as cotas mudam para os valores de cada referência.
- **Ficha técnica em PDF** de uma ponta ou de uma seleção inteira, com foto, especificações, características e o desenho em folha A4. No celular dá para compartilhar o PDF direto (WhatsApp, e-mail).
- **DXF de cada referência** para abrir no CADCraft, AutoCAD etc.
- **Link da seleção**: copia um endereço que abre a mesma lista de pontas.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `index.html`, `css/`, `js/` | O site (estático, sem servidor) |
| `data/pontas.js` | Dados das 138 famílias e 3.213 referências (campo `secao` indica a seção) |
| `cad/<familia>.dxf` / `.svg` | Desenho-modelo de cada família; as cotas são campos `#CHAVE#` preenchidos pelo app |
| `img/` | Fotos dos produtos e logo |
| `lib/` | jsPDF e svg2pdf (geração do PDF no navegador) |
| `ferramentas/` | Scripts que geram os desenhos (CadQuery + ezdxf): `modelo.py`/`desenho_cad.py` (seções 01–02) e `modelo2.py`/`desenho2.py` (seções 03–09); `para_site.py` junta os dados |

## Observações

- Desenhos sem escala: a forma do encaixe e da ponta segue as normas usuais, e as cotas seguem o catálogo.
- Nas seções 03 a 09, as letras das colunas seguem o catálogo: P = profundidade do sextavado, F = profundidade do furo, D/D1/D2 = diâmetros externos, A = medida da ponta, L1/L2 = pernas das chaves.
- Itens marcados com **!** têm referência impressa com erro ou repetida no catálogo (tabela A3TX, E6MD 10/12 75, C11TX60/70, C6TX15 pentalobular). Confirme essas referências no sistema antes de passar ao cliente.

## Publicação

O site roda no GitHub Pages (Settings → Pages → Branch `main`, pasta `/root`).
