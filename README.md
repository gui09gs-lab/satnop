# satnop — Catálogo Interativo de Pontas

Catálogo interativo de pontas, bits, ponteiras e suportes do Grupo Feromax. Os dados vêm do *Catálogo de Produtos Feromax 2023*, seções 01 (Ponteiras e Bits) e 02 (Suporte para Bits).

- **1.003 referências em 53 famílias**, com filtros por perfil, tipo, encaixe, medida, comprimento e parafuso do cliente.
- **Desenho técnico em CAD** para cada família. O desenho foi tirado do modelo 3D da medida principal da família, e as cotas mudam para os valores de cada referência.
- **Ficha técnica em PDF** de uma ponta ou de uma seleção inteira, com foto, especificações, características e o desenho em folha A4. No celular dá para compartilhar o PDF direto (WhatsApp, e-mail).
- **DXF de cada referência** para abrir no CADCraft, AutoCAD etc.
- **Link da seleção**: copia um endereço que abre a mesma lista de pontas.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `index.html`, `css/`, `js/` | O site (estático, sem servidor) |
| `data/pontas.js` | Dados das 53 famílias e 1.003 referências |
| `cad/<familia>.dxf` / `.svg` | Desenho-modelo de cada família; as cotas são campos `#CHAVE#` preenchidos pelo app |
| `img/` | Fotos dos produtos e logo |
| `lib/` | jsPDF e svg2pdf (geração do PDF no navegador) |
| `ferramentas/` | Scripts que geram os desenhos (CadQuery + ezdxf) |

## Observações

- Desenhos sem escala: a forma do encaixe e da ponta segue as normas usuais, e as cotas seguem o catálogo.
- Itens marcados com **!** têm referência impressa com erro ou repetida no catálogo (tabela A3TX, E6MD 10/12 75, C11TX60/70, C6TX15 pentalobular). Confirme essas referências no sistema antes de passar ao cliente.

## Publicação

O site roda no GitHub Pages (Settings → Pages → Branch `main`, pasta `/root`).
