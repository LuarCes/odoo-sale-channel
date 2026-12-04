# Canales de venta y control de crédito para Odoo 19

Módulo de Odoo 19 que agrega **canales de venta** (con depósito y diario de facturación propios) y **control de crédito por grupos de clientes**, bloqueando la confirmación de ventas que superan el crédito disponible.

Trabajo práctico de la Licenciatura en Sistemas (UNLa), desarrollado sobre un entorno [Doodba](https://github.com/Tecnativa/doodba).

## Qué problema resuelve

Una empresa vende por distintos canales y necesita:

- Controlar de qué depósito sale la mercadería y con qué diario contable se factura según el canal.
- Poder filtrar y agrupar ventas, entregas y facturas por canal.
- Limitar el crédito de sus clientes por canal, y evitar confirmar ventas que lo excedan.

## Funcionalidades

| Ítem | Funcionalidad | Implementación |
|---|---|---|
| 1 | Gestión de canales de venta | Modelo `sale.channel` (nombre, código único, depósito, diario) en *Ventas → Configuración → Canales de Venta* |
| 2a | Canal obligatorio en la venta | Campo `channel_id` requerido en `sale.order` |
| 2b | Almacén según canal | `onchange` que asigna el almacén de entrega del canal |
| 2c | Diario según canal | `_prepare_invoice()` usa el diario del canal |
| 2d | Canal en entregas y facturas | Campo `channel_id` en `stock.picking` y `account.move`, con filtros y agrupaciones |
| 3 | Grupos de crédito | Modelo `sale.credit.group` con crédito global, utilizado y disponible calculados |
| 4a | Control de crédito en el cliente | Booleano y grupos en `res.partner`, con al menos un grupo si está activo |
| 4b | Estado de crédito en la venta | Campo `credit_state` no editable (gris, verde, rojo) en formulario y lista |
| 4c | Bloqueo de la confirmación | `action_confirm` rechaza órdenes con crédito bloqueado |

## Flujo general

```mermaid
flowchart TD
    subgraph CONFIG["Configuración"]
        CANAL["Canal de venta<br/>depósito + diario"]
        GRUPO["Grupo de crédito<br/>canal + crédito global"]
        CLIENTE["Cliente<br/>control de crédito + grupos"]
    end

    CANAL --> GRUPO
    CLIENTE --> GRUPO
    CANAL --> ORDEN
    CLIENTE --> ORDEN
    GRUPO --> ORDEN

    ORDEN["Orden de venta<br/>cliente + canal obligatorio"] --> ESTADO["Campo Crédito<br/>sin límite, disponible o bloqueado"]
    ESTADO --> DECISION{"¿Crédito bloqueado?"}
    DECISION -- Sí --> BLOQUEO["No se puede confirmar"]
    DECISION -- No --> CONFIRMADA["Orden confirmada"]

    CONFIRMADA --> ENTREGA["Entrega<br/>sale del depósito del canal"]
    CONFIRMADA --> FACTURA["Factura<br/>usa el diario del canal"]
    CONFIRMADA --> USADO
    FACTURA --> USADO["Crédito utilizado del grupo<br/>sin facturar + facturas impagas"]
    USADO -.->|"reduce el disponible"| GRUPO
```

**Cómo se lee:**

1. **Configuración.** Se definen los canales, los grupos de crédito (cada uno pertenece a un canal) y los clientes con control de crédito, asignados a sus grupos.
2. **Orden de venta.** Al elegir cliente y canal, el sistema fija el almacén de entrega y busca el grupo de crédito del cliente para ese canal. Compara el total de la orden con el crédito disponible y muestra el estado: **sin límite** (gris), **disponible** (verde) o **bloqueado** (rojo).
3. **Confirmación.** Si el crédito está bloqueado, la orden no se puede confirmar. Si no, se confirma y se generan la entrega y la factura, ambas con el canal de la orden.
4. **El circuito se cierra.** Lo confirmado sin facturar y las facturas impagas suman al crédito utilizado del grupo, lo que reduce el crédito disponible para las próximas ventas.

## Cómo se calcula el crédito

- **Crédito utilizado** = ventas confirmadas sin facturar + saldo de facturas publicadas e impagas, de los clientes del grupo y en el canal del grupo.
- **Crédito disponible** = crédito global − crédito utilizado.
- Todo se expresa en la **moneda de la compañía**: las órdenes y facturas en otra moneda se convierten (con la cotización vigente a la fecha actual).
- Una orden parcialmente facturada solo cuenta por lo que **todavía no se facturó**, para no contar dos veces el mismo importe.
- Una factura pagada deja de consumir crédito.

## Decisiones de diseño

El enunciado dejaba algunos puntos abiertos, y se resolvieron así:

- **Un solo grupo por canal para cada cliente.** Como la venta busca "el" grupo del cliente para el canal, permitir dos grupos del mismo canal haría ambigua esa búsqueda.
- **El crédito se controla por canal.** Cada grupo cuenta solo las órdenes y facturas de su propio canal, por eso el canal viaja a las facturas.
- **Reglas validadas en el servidor.** Las restricciones (por ejemplo, grupo obligatorio con control de crédito) y el bloqueo de confirmación no dependen de la interfaz, así que valen también para importaciones o llamadas por código.
- **Los grupos se asignan desde el cliente.** En el formulario del grupo la lista de clientes es de solo lectura, para no saltear las validaciones del cliente.
- **Los clientes sin control de crédito no consumen crédito**, aunque sigan figurando en un grupo.
- **Permisos.** Los usuarios internos pueden leer canales y grupos (necesario para abrir entregas, facturas y clientes); solo el gerente de ventas los edita.

## Estructura del módulo

```
sale_channel/
├── __manifest__.py
├── models/
│   ├── sale_channel.py        # Canal de venta
│   ├── sale_credit_group.py   # Grupo de crédito y cálculo de crédito
│   ├── sale_order.py          # Canal, estado de crédito, bloqueo, factura
│   ├── stock_picking.py       # Canal en la entrega
│   ├── account_move.py        # Canal en la factura
│   └── res_partner.py         # Control de crédito en el cliente
├── security/
│   └── ir.model.access.csv
└── views/
    ├── sale_channel_views.xml
    ├── sale_credit_group_views.xml
    ├── sale_order_views.xml
    ├── stock_picking_views.xml
    ├── account_move_views.xml
    └── res_partner_views.xml
```

## Instalación

Requiere Odoo 19. Pensado para un entorno Doodba, pero funciona en cualquier instalación de Odoo.

1. Clonalo dentro de una carpeta de addons, **con el nombre `sale_channel`** (Odoo toma el nombre del módulo de la carpeta):
   ```bash
   cd odoo/custom/src/private
   git clone https://github.com/LuarCes/odoo-sale-channel.git sale_channel
   ```
   En Doodba, `private/` viene incluida por defecto en `addons.yaml`. Podés usar cualquier otra carpeta de `odoo/custom/src/`, siempre que esté listada en `addons.yaml`:
   ```yaml
   private:
     - "*"
   ```
2. Instalá el módulo (reemplazá `devel` por el nombre de tu base):
   ```bash
   docker compose run --rm odoo --stop-after-init -i sale_channel -d devel
   inv start
   ```
   Para aplicar cambios posteriores, usá `-u sale_channel`.

Dependencias: `sale_management`, `sale_stock` y `account`.

## Cómo probarlo

1. Creá dos almacenes y dos diarios de ventas, y dos canales, cada uno con su depósito y su diario.
2. Creá un grupo de crédito en un canal, con crédito global de, por ejemplo, 1000.
3. En un cliente, activá *Control de crédito* y asignale ese grupo.
4. Creá una orden con ese cliente y canal:
   - Con un total mayor al crédito disponible, el campo Crédito queda **rojo** y no se puede confirmar.
   - Con un total menor, queda **verde** y se confirma. El crédito utilizado del grupo sube.
5. Validá la entrega (sale del depósito del canal), creá la factura (usa el diario del canal) y confirmala: el crédito utilizado se mantiene. Al registrar el pago, baja.
6. Repetí con una lista de precios en otra moneda y verificá que el crédito utilizado se convierta a la moneda de la compañía.

## Limitaciones y posibles mejoras

- No incluye tests automatizados. Las pruebas realizadas fueron manuales.
- El estado de crédito y los importes de crédito son campos calculados sin almacenar, por lo que no se puede filtrar ni agrupar por ellos.
- Los mensajes de error están en español fijo, sin traducciones.
- Las órdenes creadas antes de instalar el módulo no tienen canal, y requieren elegir uno al editarlas.

## Tecnologías

Python · Odoo 19 (ORM, vistas XML, restricciones) · PostgreSQL · Docker · Doodba

## Autora

Cecilia C. · [@LuarCes](https://github.com/LuarCes)

## Licencia

LGPL-3
