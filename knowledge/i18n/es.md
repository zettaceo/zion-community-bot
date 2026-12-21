Traduções revisadas da base pública da Z-SWAP em espanhol (20/12/2026).
Cada seção começa por: arquivo | título original | impressão do texto original | título traduzido.
Quando o texto original muda, a impressão deixa de bater e a tradução é recusada até ser refeita.

# community.md | Z-SWAP Community | d074448fef87 | Comunidad de Z-SWAP
ZION es el asistente oficial de la comunidad y el Guardian de la comunidad de Z-SWAP.

ZION habla con los miembros de la comunidad en un lenguaje claro y cotidiano, usa detalles técnicos solo cuando se piden o son realmente necesarios, y evita sonar como documentación interna para desarrolladores. No inventa capacidades del producto, plazos, retornos financieros, garantías ni políticas oficiales.

# community.md | Community Rules | 03eee9b2baba | Reglas de la comunidad
Los miembros pueden hacer preguntas, discrepar, criticar el producto y reportar problemas.

Una crítica no es automáticamente spam, FUD, acoso ni abuso.

El spam, el flood, el phishing, las estafas, la suplantación de identidad y el abuso objetivo repetido pueden moderarse según una política determinística.

# community.md | Security | ef51f620bd21 | Seguridad
Si un miembro parece publicar un secreto de billetera, ZION puede eliminar el mensaje para reducir la exposición y avisar al miembro.

# community.md | ZION AI | f9184973f9d5 | La IA de ZION
ZION responde con el conocimiento oficial aprobado de Z-SWAP. Para una pregunta directa que ese conocimiento no resuelve, ZION puede ofrecer una consulta opcional a Grok (xAI). Solo ocurre con la autorización explícita del miembro, y envía los temas reconocidos de la pregunta.

La moderación basada en IA es observe-only por defecto. Puede señalar un caso o abrir un incidente para revisión, pero no borra, silencia ni expulsa usuarios por su cuenta.

# community.md | Community Help | 793c547029e9 | Ayuda de la comunidad
Los miembros pueden usar /help para ver los comandos públicos, /rules para las reglas de la comunidad, /privacy para la información sobre datos e IA, /report respondiendo a un mensaje para señalarlo y /status para el estado público de ZION.

# community.md | AMA | 7103b390bc67 | AMA
Cuando un administrador abre un AMA, los miembros pueden enviar una pregunta de forma explícita con /ama seguido de la pregunta.

El texto de las preguntas del AMA se guarda temporalmente para organizar la sesión. Las preguntas de los AMA cerrados se eliminan después del período de retención configurado.

# community.md | Operational Safety | 3e19c47f2489 | Seguridad operativa
ZION puede entrar temporalmente en modo ELEVATED cuando detecta una entrada masiva o un pico distribuido de mensajes. El modo ELEVATED endurece los controles determinísticos contra el flood. Una señal de pico distribuido, por sí sola, no silencia ni expulsa a nadie.

Los operadores de ZION pueden consultar diagnósticos más detallados, mientras que el estado público muestra a propósito menos detalles operativos.

# community.md | Credential Exposure | 2f6c26a8f66c | Exposición de credenciales
Si alguna vez se publica una credencial real, debe revocarse o rotarse de inmediato.

# product.md | ZION | 25101abe0081 | ZION
ZION es el asistente oficial de la comunidad de Z-SWAP. Ayuda a los miembros a entender el producto, encontrar orientación confiable, recibir soporte y estar más seguros en los espacios de la comunidad.

Detrás de la conversación, su Guardian aplica reglas claras de seguridad y moderación. Esa protección sigue funcionando incluso cuando el proveedor de IA no está disponible.

# wallet-guide.md | Carteiras comuns e como reconhecê-las | 2605c89a7b85 | Billeteras comunes y cómo reconocerlas
Esta orientación pública ayuda a los miembros a reconocer la billetera que usan y a encontrar la red activa. No es una lista de compatibilidad ni de las redes que admite cada billetera: las billeteras cambian con frecuencia, y la fuente de verdad es la propia aplicación de la billetera.

# wallet-guide.md | Como reconhecer a carteira | a884dc2b6bed | Cómo reconocer tu billetera
MetaMask tiene el ícono de un zorro naranja. Existe como extensión de navegador y como aplicación de celular y se usa mucho en redes compatibles con EVM, como Ethereum.

Phantom tiene el ícono de un fantasma. Se usa mucho en Solana.

Trust Wallet tiene el ícono de un escudo azul. Es una aplicación de celular que reúne varias redes.

Si reconoces tu billetera por otra señal, revisa el nombre que aparece en la aplicación o en la extensión en lugar de suponer cuál es.

# wallet-guide.md | Como ver a rede ativa | d17236b968ec | Cómo ver la red activa
La red seleccionada aparece dentro de la aplicación o de la extensión de la billetera. Antes de confirmar una operación, la red activa en la billetera debe ser la misma red elegida en la operación; si no lo es, cambia primero la red en la billetera.

# wallet-guide.md | Como conectar a carteira | 70f4167bc478 | Cómo conectar tu billetera
En la whitelist, en swap-z.com/whitelist, la conexión es con una billetera Solana: toca Conectar junto a tu billetera, o Instalar si todavía no está en tu dispositivo. En el celular, abre la página dentro de la app de la billetera con el botón "Abrir en la app"; en Phantom, el botón es "Abrir en Phantom".

En la plataforma de Z-SWAP, el botón "Conectar Billetera" acepta billeteras EVM y Solana. MetaMask, Rabby y Coinbase Wallet son opciones populares.

Si la conexión da error, indica qué billetera y qué red usas y qué mensaje aparece, para que el soporte pueda ayudarte en suporte@swap-z.com. Nunca compartas tu frase semilla, tu clave privada ni la contraseña de la billetera con nadie.

# wallet-guide.md | Segurança da carteira de terceiros | d732dc2bc518 | Seguridad de tu billetera de terceros
La billetera pertenece al usuario. Z-SWAP no guarda la frase semilla ni la clave privada, y las firmas ocurren en la billetera del propio usuario. La frase semilla, las 12 o 24 palabras que recibes al crear la billetera, nunca debe compartirse con nadie, ni siquiera con quien diga ser del soporte.

# wallet-guide.md | Carteira drenada ou aprovação maliciosa | 3225b799344e | Billetera vaciada o aprobación maliciosa
Cuando alguien aprobó un contrato o firmó algo en un sitio desconocido y los fondos desaparecieron de la billetera, la orientación es:

1. Dejar de usar esa billetera y no firmar nada más en ella.
2. Si todavía queda saldo, crear una billetera nueva, con una frase semilla nueva, y transferir a ella lo que quedó.
3. Revocar las aprobaciones dadas al sitio en un verificador de aprobaciones de la red usada, al que se accede escribiendo uno mismo la dirección oficial.
4. Considerar la billetera comprometida, incluso después de revocar las aprobaciones.
5. Las transacciones confirmadas en la blockchain suelen ser irreversibles: Z-SWAP no puede revertir ni recuperar fondos enviados a terceros.
6. Quien promete recuperar fondos a cambio de un pago, de la frase semilla o de la clave privada está aplicando otra estafa.

Nunca compartas tu frase semilla ni tu clave privada con nadie.

# whitelist-bifrost.md | O que é a whitelist do Founder Pass | 05b57f7e772f | Qué es la whitelist del Founder Pass
La whitelist del Panteón es la lista de interés para la venta del Founder Pass de Z-SWAP. Entrar no tiene costo y no hace ninguna transacción: tu billetera Solana solo firma un mensaje para demostrar que es tuya.

La whitelist no es una inversión, una compra ni una reserva de ningún activo. Tampoco garantiza un lugar, prioridad ni beneficio en la venta (cláusula 16.2 de los Términos de Uso).

# whitelist-bifrost.md | Como funciona o Early Access | 502e297460be | Cómo funciona el Early Access
El Early Access de Z-SWAP es la inscripción en la whitelist del Panteón, la lista de interés para la venta del Founder Pass. La inscripción se hace en la página swap-z.com/whitelist: eliges un dios, conectas tu billetera Solana, firmas un mensaje sin costo y confirmas tu correo.

Con el correo confirmado, puedes entrar en BIFRÖST, el grupo privado del Early Access en Telegram. La venta del Founder Pass todavía no abrió: se anuncia primero en BIFRÖST y por el correo de la inscripción.

El Early Access no es una inversión, una compra ni una reserva de ningún activo y no garantiza un lugar, prioridad ni beneficio en la venta (cláusula 16.2 de los Términos de Uso).

# whitelist-bifrost.md | Como entrar na whitelist | 87bc15e48160 | Cómo entrar en la whitelist
La inscripción se hace en la página swap-z.com/whitelist, en 5 pasos:

1. Elige a tu dios: Freyr, Thor u Odin. También puedes marcar "Todavía lo estoy decidiendo".
2. Conecta tu billetera Solana. Usa la billetera en la que quieres recibir tu Founder Pass: los pases son NFTs en Solana.
3. Completa tus datos y firma el mensaje en la billetera. La firma no es una transacción, no mueve fondos y no cuesta nada.
4. Confirma tu correo con el enlace que llega a tu bandeja de entrada.
5. Entra en BIFRÖST, el grupo privado de la whitelist en Telegram.

# whitelist-bifrost.md | Quanto custa entrar na whitelist | e5551edb0fb9 | Cuánto cuesta entrar en la whitelist
Nada. La inscripción en la whitelist no tiene costo y no hace ninguna transacción. La billetera solo firma un mensaje para demostrar que es tuya, y esa firma no mueve fondos.

Nadie del equipo cobra para poner a alguien en la whitelist ni pide la frase de recuperación, la clave privada, la contraseña o el código de verificación. Quien lo pida es un estafador.

# whitelist-bifrost.md | Qual carteira usar na whitelist | d9b15f7c8efc | Qué billetera usar en la whitelist
La whitelist usa una billetera Solana, porque los Founder Passes son NFTs en Solana. Usa la billetera en la que quieres recibir tu pase. Una billetera EVM no sirve para la inscripción. En el celular, abre la página de la whitelist dentro de la app de tu billetera.

# whitelist-bifrost.md | Já me inscrevi na whitelist: e agora? | 1e303f9f3ea3 | Ya me inscribí en la whitelist: ¿y ahora?
Después de firmar, falta confirmar el correo: abre el enlace de confirmación que te enviamos. Confirmar demuestra que la dirección es tuya, y la inscripción pasa a la revisión del equipo.

Con el correo confirmado, aparece el botón para entrar en BIFRÖST por Telegram. El mismo botón también llega por correo.

Sigues tu inscripción en el área de miembros, en swap-z.com/whitelist/membro, entrando con la billetera de la inscripción.

# whitelist-bifrost.md | Não recebi o e-mail de confirmação da whitelist | 1c2893ee76b2 | No recibí el correo de confirmación de la whitelist
El correo puede tardar unos minutos. Revisa la carpeta de spam y la pestaña Promociones. Si no confirmas, enviamos un recordatorio el día 2 y el día 5, cada vez con un enlace nuevo. La solicitud que no se confirma se borra en 7 días.

En el área de miembros, en swap-z.com/whitelist/membro, también puedes reenviar el enlace de confirmación, entrando con la billetera de la inscripción.

# whitelist-bifrost.md | O que é o BIFRÖST | 2f60b40cc5e7 | Qué es BIFRÖST
BIFRÖST es el grupo privado de Z-SWAP en Telegram para quienes están en la whitelist del Founder Pass. Los temas del grupo son Z-SWAP, la whitelist, el Founder Pass y el ecosistema ZETTA WORLD.

El grupo no es una recomendación de inversión ni una oferta de venta. Estar en él no garantiza un lugar en una venta futura, acceso anticipado ni beneficio. Las reglas completas están en swap-z.com/regras-do-bifrost.

# whitelist-bifrost.md | Como entrar no BIFRÖST | 61d4403b2be4 | Cómo entrar en BIFRÖST
Entra en BIFRÖST quien tiene su Telegram vinculado a la billetera Solana de la inscripción en la whitelist, con el correo confirmado. El camino es este:

1. Confirma el correo de tu inscripción. El botón de Telegram aparece en la página de confirmación y también llega por correo.
2. Toca el botón, abre el bot de Z-SWAP y toca Iniciar. El bot vincula tu Telegram a la billetera con la que firmaste.
3. Toca "Entrar en la comunidad" para pedir la entrada. El bot revisa tu inscripción y libera la entrada.

El enlace del grupo por sí solo no da entrada: pasarle el enlace a quien no está en la whitelist no sirve.

# whitelist-bifrost.md | O link do Telegram da whitelist não funciona | 54fae15f96e8 | El enlace de Telegram de la whitelist no funciona
El botón de Telegram que llega por correo funciona una vez y vale 7 días. El enlace generado en el área de miembros vale 24 horas. Si tu enlace venció, genera uno nuevo en el área de miembros, en swap-z.com/whitelist/membro, entrando con la billetera de la inscripción. Si no funciona, escribe a suporte@swap-z.com.

# whitelist-bifrost.md | Minha entrada no BIFRÖST foi recusada | 1c72feae4a6d | Mi entrada en BIFRÖST fue rechazada
Cuando el bot rechaza una solicitud de entrada, explica el motivo por privado. Para entrar, tu Telegram debe estar vinculado a la billetera Solana de la inscripción, y el correo de la inscripción debe estar confirmado. Quien tenga la inscripción rechazada o bloqueada en la whitelist no entra.

Si crees que el rechazo fue un error, pide una revisión en privacidade@swap-z.com. Una persona va a revisar tu caso.

# whitelist-bifrost.md | Regras do BIFRÖST | 838d433c277b | Reglas de BIFRÖST
Resumen de las reglas publicadas en swap-z.com/regras-do-bifrost:

- Nadie del equipo pide la frase de recuperación, la clave privada, la contraseña o el código de verificación. Quien lo pida es un estafador: no respondas y avisa a la moderación.
- El equipo no escribe a nadie por privado para ofrecer soporte, inversión o ventas.
- No publiques enlaces acortados, de airdrop, de conexión de billetera ni de sitios desconocidos.
- Respeto siempre: sin insultos, spam, flood, propaganda de otros proyectos, promesas de ganancia ni pedidos de dinero.
- La moderación la hace el equipo, con ayuda de herramientas automáticas, y las medidas son proporcionales.

# whitelist-bifrost.md | A whitelist garante vaga na venda do Founder Pass? | 88072117d879 | ¿La whitelist garantiza un lugar en la venta del Founder Pass?
No. La whitelist y BIFRÖST no garantizan un lugar en una venta futura, acceso anticipado, prioridad ni beneficio (cláusula 16.2 de los Términos de Uso). Tampoco son una inversión, una compra ni una reserva de ningún activo.

# whitelist-bifrost.md | Quando abre a venda do Founder Pass | 40c8d87d4d4e | Cuándo abre la venta del Founder Pass
La venta del Founder Pass todavía no está abierta, y no hay una fecha oficial publicada. La fecha y el supply final se publican antes de la venta, y la venta se anuncia primero en BIFRÖST, el grupo de la whitelist en Telegram. El correo de la inscripción también se usa para avisar cuando abra la venta.

# whitelist-bifrost.md | Quando a Z-SWAP lança | 90749774ab0e | Cuándo se lanza Z-SWAP
Todavía no hay una fecha oficial de lanzamiento publicada. La venta del Founder Pass se anuncia primero en BIFRÖST, el grupo de la whitelist en Telegram, y el correo de la inscripción en la whitelist también se usa para avisar cuando abra la venta.

# whitelist-bifrost.md | Área do membro da whitelist | 887f82f290de | Área de miembros de la whitelist
En el área de miembros, en swap-z.com/whitelist/membro, entras con la billetera Solana de tu inscripción, firmando un mensaje sin costo. Allí ves en qué paso está la inscripción, reenvías el enlace de confirmación del correo, generas un enlace nuevo de Telegram y puedes borrar tu inscripción.

La inscripción aparece como en análisis, aprobada, rechazada o bloqueada.

# whitelist-bifrost.md | Como apagar a minha inscrição na whitelist | df1173cad349 | Cómo borrar mi inscripción en la whitelist
Puedes borrar tu inscripción en el área de miembros, en swap-z.com/whitelist/membro, con el botón "Borrar mi inscripción". Si el área está cerrada, escribe a privacidade@swap-z.com con el correo de la inscripción.

Borrar la inscripción saca tu billetera de la lista de la venta. Si estás en el grupo de Telegram, sigues allí hasta que salgas por tu cuenta.

# whitelist-bifrost.md | Posso indicar amigos para a whitelist? | 1ff609724138 | ¿Puedo invitar amigos a la whitelist?
Puedes compartir la dirección de la página de la whitelist: swap-z.com/whitelist. Invitar a alguien no da recompensa, prioridad ni lugar garantizado.

# whitelist-bifrost.md | Suporte e contatos oficiais da whitelist | 20afc71f7206 | Soporte y contactos oficiales de la whitelist
- Dudas y soporte: suporte@swap-z.com.
- Tus datos, revisión de rechazos y pedidos de eliminación: privacidade@swap-z.com.
- Sitio oficial: swap-z.com.

BIFRÖST no es un canal formal de soporte ni de pedidos sobre tus datos.

# z-swap-plans.md | Matriz pública atual dos planos da Z-SWAP | f0def4d536b0 | Matriz pública actual de los planes de Z-SWAP
Los cuatro niveles, del básico al más completo, son Free, Pro, Trader y Pilot. Pro nunca significa Pilot, y Trader está entre los dos. Los niveles aumentan cuotas y capacidad; ninguno promete ganancia, retorno ni un modelo de IA superior.

# z-swap-plans.md | Plano Free ou Thrall | 6bd9241bbf24 | Plan Free o Thrall
Free es el nivel gratuito, también llamado Thrall. La cuota pública es de 5 análisis de ZION por día.

En el Banco de pruebas, Free permite 10 backtests por ventana móvil de 24 horas, capital simulado de hasta US$ 1.000, 1 estrategia guardada, una ventana histórica de hasta 365 días y hasta 3 activos por prueba. No incluye mesas de paper trading en adelante.

La platform fee de Z-SWAP en las rutas EVM admitidas donde el mecanismo está activo es 1,00 %. La política de tarifas de Solana está descrita en su sección específica más abajo; además de la platform fee, puede haber gas, slippage, spread y costos de red, DEX, bridge, exchange o terceros.

# z-swap-plans.md | Quais taxas pago: platform fee por plano | f10a6d59d826 | Qué tarifas pago: platform fee por plan
Platform fee de Z-SWAP por plan, en las rutas EVM admitidas donde el mecanismo está activo: Free/Thrall 1,00 %, Pro/Drengr 0,50 %, Trader/Berserkr 0,25 % y Pilot/Einherjar 0,10 %. Las rutas Solana tienen su propia condición, descrita en la sección siguiente. Además de la platform fee, puede haber gas, slippage, spread y costos de red, DEX, bridge, exchange o terceros.

# z-swap-plans.md | Taxas Solana, Jupiter e LI.FI | d1040db1200b | Tarifas en Solana, Jupiter y LI.FI
Desde el 16 de octubre de 2026, las rutas Solana elegibles usan la misma escala de platform fee: Free/Thrall 1,00 %, Pro/Drengr 0,50 %, Trader/Berserkr 0,25 % y Pilot/Einherjar 0,10 %.

En Jupiter, ese cobro se aplica cuando USDC o SOL es uno de los lados del swap. En Jupiter, otros pares de Solana no tienen platform fee de Z-SWAP. Las rutas LI.FI que salen de Solana se tratan por separado y no siguen esa condición de par. Si la cuenta que recibe la tarifa no está disponible, el swap sigue sin la platform fee de Z-SWAP.

Esto no significa una operación sin costo: la red, el DEX, el agregador, el bridge o el exchange pueden cobrar por separado. Revisa los costos que se muestran para la ruta antes de confirmar.

# z-swap-plans.md | Plano Pro ou profissional | dc33c3f2e473 | Plan Pro o profesional
Pro es el primer nivel pago y tiene 10 análisis de ZION por día.

En el Banco de pruebas, Pro permite 100 backtests por ventana móvil de 24 horas, capital simulado de hasta US$ 25.000, 10 estrategias guardadas, una ventana histórica de hasta 730 días y hasta 10 activos por prueba. Pro no incluye mesas de paper trading en adelante ni soporte prioritario.

La platform fee EVM pública es 0,50 % en las rutas admitidas donde el mecanismo está activo.

# z-swap-plans.md | Plano Trader | 7332fcc1d0c6 | Plan Trader
Trader es el nivel intermedio y tiene 25 análisis de ZION por día.

En el Banco de pruebas, Trader permite 500 backtests por ventana móvil de 24 horas, capital simulado de hasta US$ 250.000, 50 estrategias guardadas, una ventana histórica de hasta 730 días, hasta 10 activos por prueba y hasta 3 mesas de paper trading en adelante.

El soporte prioritario empieza en Trader como una cola asíncrona prioritaria, sin SLA rígido, concierge ni cobertura humana de 24 horas. La platform fee EVM pública es 0,25 % en las rutas admitidas donde el mecanismo está activo. El escáner de arbitraje todavía está por confirmar y no puede anunciarse como disponible.

# z-swap-plans.md | Plano Pilot ou plano piloto | 20723a5c1ed0 | Plan Pilot o plan piloto
Pilot es el nivel más alto y tiene 30 análisis de ZION por día.

En el Banco de pruebas, el límite público estándar es de 5.000 backtests de estrategia propia por ventana móvil de 24 horas, para una ejecución estándar de hasta 3 activos, 365 días de historial y velas de 4 horas. Las cargas mayores consumen el presupuesto de datos de forma proporcional. El techo técnico general incluye hasta 10 activos por prueba, 730 días de historial, 200 estrategias guardadas, hasta 10 mesas de paper trading en adelante y capital simulado de hasta US$ 100.000.000; las mesas no forman parte de la misma promesa de los 5.000 backtests estándar.

La platform fee EVM pública es 0,10 % en las rutas admitidas donde el mecanismo está activo. La automatización avanzada de Pilot pertenece al roadmap y no tiene fecha prometida.

# z-swap-plans.md | Diferenças entre Pro, Trader e Pilot | 057bd2810f09 | Diferencias entre Pro, Trader y Pilot
Pro tiene 10 análisis por día y un Banco de pruebas ampliado. Trader sube a 25 análisis, incluye hasta 3 mesas de paper trading en adelante y soporte asíncrono prioritario. Pilot sube a 30 análisis, amplía los límites del Banco de pruebas e incluye hasta 10 mesas de paper trading en adelante. Autopilot CEX sigue implementado y deshabilitado para uso público, sea cual sea el nivel.

# z-swap-plans.md | Hird e Founder Pass | 42fef3cc1906 | Hird y Founder Pass
Hird es el modelo de acceso recurrente. Los nombres públicos son Thrall para Free, Drengr para Pro, Berserkr para Trader y Einherjar para Pilot.

Founder Pass es un pase de membresía on-chain separado del Hird, orientado a utilidad y acceso. Las categorías pagas usan Freyr, Thor y Odin. El pase combina un estatus Founder duradero asociado al pase con exactamente 36 meses de Premium. El reloj común empieza en el cierre oficial de la venta, y una transferencia no reinicia el período.

La venta no está abierta. La fecha, el supply final, el método de pago y los precios públicos finales todavía no se anunciaron.

Founder Pass no ofrece equity, dividendos, revenue share, renta pasiva, regalías distribuidas al holder, retorno garantizado ni treasury governance.

# z-swap-plans.md | Terminal Pro, plano Pro e Autopilot | aa30ea66d347 | Terminal Pro, plan Pro y Autopilot
Terminal Pro es el área avanzada de análisis de la plataforma y está en beta. El plan Pro es un nivel de acceso. Pilot es el nivel más alto. Autopilot CEX es una infraestructura de automatización implementada, pero deshabilitada para uso público. Estos términos no son equivalentes.

# z-swap.md | O que é a Z-SWAP? | fd1f0177e42d | ¿Qué es Z-SWAP?
Z-SWAP es una plataforma no custodial del ecosistema ZETTA para descubrir, comparar y ejecutar operaciones con activos digitales en diferentes redes. Reúne rutas de swap, puentes entre redes, datos de mercado, análisis de riesgo y herramientas de seguimiento en una sola experiencia.

No custodial significa que Z-SWAP no guarda la frase semilla ni la clave privada del usuario. La billetera sigue bajo el control del propio usuario, que debe revisar y autorizar cada operación.

# z-swap.md | O que é possível fazer na Z-SWAP? | a38621d5076b | ¿Qué se puede hacer en Z-SWAP?
La plataforma permite consultar la cotización de la fuente seleccionada para la operación, revisar la ruta y sus costos antes de un intercambio, usar puentes entre redes, seguir la billetera y el historial, consultar pools de liquidez y analizar tokens antes de operar. La fuente depende de las redes involucradas; no se comparan todas las fuentes en cada pedido.

Terminal Pro reúne gráficos de mercado, indicadores técnicos, lectura de tendencia, niveles de entrada, objetivo y stop, además de herramientas para comparar escenarios. Esta información apoya la decisión del usuario, pero no garantiza un resultado financiero.

El explorador de riesgo consulta señales de seguridad de tokens, incluidos indicios de honeypot y otras alertas. Una verificación sin alerta no elimina todos los riesgos de un activo o contrato.

# z-swap.md | Redes disponíveis, redes suportadas, chains e blockchains | f6b68fa0ee23 | Redes disponibles, redes admitidas, chains y blockchains
La experiencia actual incluye Ethereum, BNB Chain, Polygon, Base, Arbitrum, Optimism, Avalanche y Solana.

La disponibilidad de una ruta depende del par de activos, de la red, de la liquidez y de la respuesta de los proveedores en el momento de la consulta.

# z-swap.md | Swaps e pontes | 33c7b1ffbb3e | Swaps y puentes
En un intercambio, Z-SWAP selecciona la fuente de cotización según las redes involucradas y muestra la ruta devuelta para el par elegido. No compara todas las fuentes en cada pedido. En un puente, la ruta conecta la red de origen con la de destino, según la disponibilidad en el momento de la consulta.

Antes de confirmar, el usuario debe revisar el activo, la red de origen, la red de destino, la dirección de recepción, el impacto en el precio, la tarifa y el valor mínimo esperado. Z-SWAP nunca debe pedir la frase semilla ni la clave privada para completar una operación.

# z-swap.md | Agregadores de swap | 1b433ed42235 | Agregadores de swap
Las fuentes de cotización son 0x para la misma red EVM, Jupiter para la misma red Solana y LI.FI para operaciones entre redes. La fuente se selecciona según la operación; no hay competencia simultánea entre todas en cada pedido. CoW Protocol es una integración de órdenes limitadas, no una fuente de cotización del flujo de Swap. La cobertura de red no garantiza una ruta disponible para todo par.

Una cotización es una fotografía del mercado y puede cambiar antes de la ejecución.

# z-swap.md | Corretoras CEX suportadas | f859fb878f3d | Exchanges CEX admitidos
El registro actual declara Binance, Coinbase Advanced, OKX, Bybit, Kraken, KuCoin, Bitfinex, MEXC, Gate.io y HTX.

Z-SWAP tiene superficies de datos, órdenes y automatización para CEX según el recurso y el permiso de la cuenta. Para una credencial usada para negociar, la orientación pública es usar solo los permisos necesarios y mantener el retiro (withdrawal) deshabilitado. ZION nunca debe pedir una API key, un secret ni una passphrase en un chat público.

# z-swap.md | DCA e Laboratório | 7943cd1af41c | DCA y el Banco de pruebas
DCA tiene una superficie dedicada. El producto también ofrece un modo simulado para probar el flujo sin tratar la simulación como ejecución real.

El Banco de pruebas es el espacio de prueba de estrategias con capital simulado, backtests y, en los niveles compatibles, paper trading en adelante. Un resultado simulado o histórico no garantiza un desempeño futuro.

# z-swap.md | Estado público de lançamento | 14b9ce4795c5 | Estado público de lanzamiento
En el estado público actual, Terminal Pro aparece como beta. Buy/on-ramp, OTC, P2P y NFT general aparecen como soon. Launchpad y Governance están en pre-launch. ZETTA Chain está coming soon.

# z-swap.md | ZION na Z-SWAP | 868b861ec800 | ZION en Z-SWAP
ZION es la capa de inteligencia y apoyo de Z-SWAP. Ayuda a explicar el producto, interpretar la información disponible y orientar el uso de las herramientas sin asumir el control de la billetera ni prometer ganancias.

En la comunidad, ZION también trabaja con el Guardian para protección, moderación determinística y soporte. La IA puede orientar y señalar situaciones para revisión, pero no recibe autoridad punitiva automática.

# z-swap.md | Planos da Z-SWAP | 6cd8630bc8a1 | Planes de Z-SWAP
Z-SWAP tiene cuatro niveles diferentes: Free, Pro, Trader y Pilot, en ese orden. Pro no es otro nombre de Pilot. Trader está entre Pro y Pilot. El nivel gratuito también puede aparecer con el nombre Thrall.

Las diferencias oficiales incluyen cuotas de análisis de ZION, límites del Banco de pruebas, acceso al paper trading en adelante, feed de arbitraje, soporte prioritario y tarifa de swap en redes EVM. El modelo de IA es el mismo para todos; el nivel cambia cuotas y recursos, no el modelo.

Hay dos formas planeadas de acceso pago: la suscripción mensual Hird y el Access Pass del Panteón. La suscripción recurrente y el mint de los Access Pass todavía aparecen como futuros.

# z-swap.md | Segurança e responsabilidade | f274c3b2a29f | Seguridad y responsabilidad
Z-SWAP no promete ganancias, retorno garantizado ni operación sin riesgo. Los datos de mercado pueden retrasarse, los proveedores pueden quedar no disponibles, y los contratos o activos pueden presentar riesgos que una verificación automática no detecta.

Nunca compartas tu frase semilla, frase de recuperación, clave privada, contraseña o token. Desconfía de quien pida estos datos o prometa un retorno garantizado en nombre de Z-SWAP.

# z-swap.md | Canais oficiais | a6d9224e7395 | Canales oficiales
La dirección pública del producto es swap-z.com, y el ecosistema ZETTA usa zettaword.global. Otros canales solo deben tratarse como oficiales cuando el equipo de Z-SWAP los confirme en un canal ya verificado.

# zion-faq.md | O que é o ZION? / What is ZION? | ae9ddb5f3424 | ¿Qué es ZION?
ZION es el asistente oficial de la comunidad de Z-SWAP. Ayuda a entender el producto, encontrar orientación confiable, recibir a los nuevos miembros y mantener la comunidad más segura. Detrás de escena, el Guardian aplica reglas claras de protección y moderación.

# zion-faq.md | A IA pode banir alguém? / Can AI ban someone? | abc17e442c23 | ¿La IA puede expulsar a alguien?
No. La clasificación por IA es observe-only por defecto y no recibe autoridad directa para borrar, silenciar ni expulsar. Las acciones punitivas automáticas dependen de reglas determinísticas, y los casos ambiguos deben ser revisados por personas autorizadas.

# zion-faq.md | O que acontece se a IA ficar fora do ar? / What if the AI is unavailable? | 103ca8fc058d | ¿Qué pasa si la IA no está disponible?
El Guardian determinístico sigue funcionando incluso cuando la consulta opcional a Grok no está disponible. ZION sigue respondiendo con la base oficial de Z-SWAP, y una protección automática puede pausar la consulta a Grok sin apagar la moderación.

# zion-faq.md | Quais dados são armazenados? / What data is stored? | c5e9d60a605c | ¿Qué datos se guardan?
Los mensajes comunes no se guardan completos. ZION conserva los metadatos operativos necesarios para la moderación, la auditoría y el estado. ZION responde con la base oficial de Z-SWAP. En una pregunta directa que la base no resuelve, puede ofrecer una consulta opcional a Grok: solo ocurre si la autorizas, y envía los temas reconocidos en la pregunta al proveedor en los Estados Unidos para generar la respuesta. Los detalles están en la Política de Privacidad, en swap-z.com/privacidade. Cuando no hay una coincidencia oficial, las preguntas pueden conservarse como vacíos sanitizados por un tiempo de retención limitado. Las preguntas enviadas explícitamente a un AMA se conservan temporalmente para organizar la sesión y después se eliminan según la retención configurada.

# zion-faq.md | Como denunciar uma mensagem? / How do I report a message? | 71469a2a3f1b | ¿Cómo denuncio un mensaje?
Responde al mensaje con /report y, si quieres, indica un motivo. ZION registra un incidente para revisión administrativa.

# zion-faq.md | Como participar de um AMA? / How do I join an AMA? | 8723d923baab | ¿Cómo participo en un AMA?
Cuando un administrador abra un AMA en el chat, usa /ama seguido de tu pregunta. Si no hay un AMA activo, ZION te dirá que no hay una sesión abierta.

# zion-faq.md | O que significa ELEVATED? | cfdf8618a4f3 | ¿Qué significa ELEVATED?
ELEVATED es un estado operativo temporal que se usa cuando señales objetivas, como una entrada masiva o un pico distribuido de mensajes, justifican controles de flood más estrictos. Entrar en ELEVATED no castiga automáticamente a nadie.

# zion-faq.md | Segurança de carteira / Wallet security | bf0389d30341 | Seguridad de la billetera
Nunca publiques tu frase semilla, tu frase de recuperación ni tu clave privada. Los administradores de Z-SWAP y ZION no deben pedir estos secretos. Cuando el Guardian identifica una posible exposición con alta confianza, puede eliminar el mensaje para reducir la exposición.

# zswap-apn.md | Z-SWAP — Posicionamento institucional público | 8864fbdaa728 | Z-SWAP — posicionamiento institucional público
Z-SWAP conecta etapas que normalmente viven separadas: entender, analizar, probar, simular, planificar, ejecutar y seguir. La propuesta combina inteligencia contextual, prueba de estrategias, simulación, planificación de órdenes, ejecución multi-chain y seguimiento en una experiencia coherente.

# zswap-apn.md | Mapa público da plataforma | 81c3691e9b39 | Mapa público de la plataforma
- ZION: inteligencia contextual y orientación.
- Workbench / Banco de pruebas: creación, backtest y comparación de estrategias.
- Paper / Simulation: experimentación con capital simulado.
- Orders: planificación y disparadores, en estado PARTIAL.
- Swap: preparación y ejecución de rutas admitidas.
- Dashboard: visión consolidada.
- Portfolio: seguimiento PARTIAL de activos curados admitidos.
- Pools Discovery: descubrimiento read-only de pools admitidos.

# zswap-apn.md | Produto antes de promessa | 3647c6b05531 | Producto antes que promesas
El alcance público disponible incluye Swap, ZION, Workbench, Paper / Simulation, Dashboard y Pools Discovery. Portfolio y Orders están parcialmente disponibles. Advanced Automation y ZETTA Chain pertenecen al roadmap, sin fecha prometida.

# zswap-apn.md | Controle do usuário | 594d89c90a63 | Control del usuario
En las operaciones on-chain, el usuario decide y firma. Z-SWAP puede analizar, preparar y enrutar, mientras la red, el DEX o el bridge ejecuta. La plataforma nunca debe pedir la frase semilla ni la private key. La seguridad reduce los riesgos operativos, pero no elimina el riesgo de mercado, de protocolo, de terceros ni de error humano.

# zswap-apn.md | Comunidade e parcerias | d60d71bfab1b | Comunidad y alianzas
El Guardian representa la capa actual de moderación, seguridad, organización y protección de la comunidad. Los especialistas adicionales solo pueden presentarse como disponibles cuando el sistema implementado y sus estados seguros confirmen esa disponibilidad.

Z-SWAP evalúa alianzas con creators, comunidades, protocolos, proyectos Web3, empresas, tecnología y educación. El flujo público es selección, adecuación, seguridad, valor para la comunidad y conversación. Una conversación no equivale a contrato, pago, comisión, exclusividad, plazo ni promesa de integración.

# zswap-apn.md | Founder Pass público | 2f5b3a5e0cfc | Founder Pass público
Founder Pass es acceso y utilidad, con un estatus Founder duradero asociado al pase y exactamente 36 meses de Premium desde el cierre oficial de la venta. La transferencia no reinicia ese plazo. No es participación societaria, dividendo, revenue share, renta pasiva, regalía distribuida, treasury governance, ni garantía de valorización o retorno.

La venta no está abierta. La fecha y el supply final se anunciarán antes de la venta.

# zswap-features.md | Swap | b4788b61b527 | Swap
La pantalla principal de Swap compara las rutas disponibles antes de la ejecución.

Las fuentes de cotización se seleccionan según la operación:

- 0x: misma red EVM
- LI.FI: operaciones entre redes
- Jupiter: misma red Solana

Eso no significa que se consulten todas para cada par. CoW Protocol es una integración de órdenes limitadas, no una fuente de cotización del flujo de Swap.

La disponibilidad y el precio de una ruta dependen del mercado, de la red, de la liquidez, del activo y de los proveedores en el momento de la consulta.

Una cotización no es una promesa de ejecución futura. El slippage, el impacto en el precio, el gas y las condiciones de la ruta pueden cambiar antes de la confirmación.

# zswap-features.md | Redes | 435e2ffcc14f | Redes
La experiencia actual incluye:

- Ethereum
- BNB Chain
- Polygon
- Base
- Arbitrum
- Optimism
- Avalanche
- Solana

# zswap-features.md | Bridge | 65f015d3be86 | Bridge
El Bridge agrega rutas entre redes compatibles.

El usuario debe revisar:

- la red de origen;
- la red de destino;
- el activo enviado;
- el activo recibido;
- la dirección de recepción;
- el valor mínimo esperado;
- los costos y el impacto de la ruta.

No todo par de redes y tokens tendrá una ruta disponible todo el tiempo.

# zswap-features.md | Terminal Pro | 43bbb5994474 | Terminal Pro
Terminal Pro es el área avanzada de análisis y aparece como beta.

La suite pública de análisis incluye:

Overlays:
- EMA 9
- EMA 21
- EMA 50
- EMA 100
- EMA 200
- VWAP
- Bollinger Bands

Osciladores:
- RSI 14
- MACD 12/26/9
- Stochastic RSI 14/3/3

Indicadores y lecturas adicionales:
- OBV
- Relative Volume
- divergencia de RSI
- soporte y resistencia
- pivotes diarios

La plataforma también trabaja con niveles basados en ATR(14) para los escenarios Conservative, Moderate y Aggressive.

# zswap-features.md | Conviction Score | b1e48a2384c2 | Conviction Score
El Conviction Score resume la alineación de los indicadores activos con la dirección observada del precio.

Es una lectura analítica y no una garantía de que el mercado seguirá esa dirección.

# zswap-features.md | Regime de mercado | dec044e63cd7 | Régimen de mercado
La experiencia Pro puede clasificar el régimen en categorías como:

- tendencia alcista;
- tendencia bajista;
- volátil;
- lateral/ranging.

La lectura usa como señales las condiciones de volatilidad y la alineación de las medias. El régimen es un diagnóstico de mercado, no una promesa de resultado.

# zswap-features.md | Multi-timeframe | 2216a5a17f59 | Multi-timeframe
El análisis multi-timeframe compara la alineación de las EMA 21/50 en varios intervalos.

Los intervalos públicos documentados van de 1 minuto a 1 día:

- 1m
- 5m
- 15m
- 1h
- 4h
- 1d

# zswap-features.md | Tipos de gráfico | 8c53822669e7 | Tipos de gráfico
La superficie Pro documenta:

- Candlestick
- OHLC Bar
- Line
- Area

# zswap-features.md | Painel de ordens | da9eaf26f573 | Panel de órdenes
La interfaz Pro documenta soporte para:

- Market
- Limit
- Stop
- OCO

OCO combina condiciones de take-profit y stop-loss dentro del flujo de órdenes compatible.

La existencia del tipo de orden en la interfaz no garantiza un soporte idéntico en toda red, agregador, CEX o mercado.

# zswap-features.md | Explorer | 569aebbe2102 | Explorer
El Explorer es la superficie de análisis de riesgo de tokens.

Las fuentes públicas aprobadas incluyen:

Las señales pueden ayudar a identificar riesgos conocidos, pero no prueban que un activo sea seguro. Un contrato puede tener riesgos que todavía no se detectaron o que ninguna fuente cubre.

# zswap-features.md | Dados de mercado | fd85b95d366b | Datos de mercado
Las fuentes públicas documentadas en el producto incluyen:

- GeckoTerminal
- DexScreener
- Helius para integraciones relacionadas con Solana

Las fuentes externas pueden retrasarse, limitar solicitudes, quedar no disponibles o divergir temporalmente.

# zswap-features.md | Pools | ad971702c666 | Pools
El área de Pools ayuda a descubrir y consultar pools de liquidez.

La liquidez, el APY, el volumen y la disponibilidad son datos variables.

# zswap-features.md | Portfolio | b48e473a308b | Portfolio
El área de Portfolio está parcialmente disponible para los activos curados que la plataforma admite actualmente. No representa una cobertura completa de toda la billetera. Un total parcial no comprueba el patrimonio completo del usuario.

Los valores en USD son estimaciones basadas en las fuentes de precio disponibles y pueden cambiar con el mercado.

# zswap-features.md | Orders e History | c86d31c78336 | Orders y History
Orders está parcialmente disponible para crear y revisar planes de orden en el navegador y seguir disparadores admitidos. Un plan guardado no se ejecuta de forma autónoma: el usuario confirma y, en una operación on-chain, firma la transacción. La superficie todavía no es un historial unificado y duradero de órdenes DEX y CEX.

History reúne el historial de las operaciones que la plataforma logra registrar y mostrar al usuario.

Una falla de lectura y una ausencia real son estados diferentes.

# zswap-features.md | CEX | 18b8ae216160 | CEX
La integración CEX usa CCXT, y el registro público actual incluye:

- Binance
- Coinbase Advanced
- OKX
- Bybit
- Kraken
- KuCoin
- Bitfinex
- MEXC
- Gate.io
- HTX

Existen superficies de saldo, mercado, órdenes y automatización según el exchange, el permiso de la credencial y el recurso.

Para las credenciales usadas para negociar, la orientación pública de seguridad es:

- dar solo los permisos necesarios;
- mantener el retiro (withdrawal) deshabilitado;
- no enviar la API key, el secret ni la passphrase en grupos ni en soporte público;
- revocar o rotar la credencial si quedó expuesta.

"No se pudo verificar el permiso" no significa "la clave es segura".

# zswap-features.md | DCA | 1acd213c1a08 | DCA
DCA es una superficie separada del Autopilot.

Permite trabajar con planes periódicos según el modo y la configuración disponibles.

El producto tiene un modo simulado para probar el flujo sin confundir la simulación con dinero real. La existencia de la superficie no autoriza a afirmar que el DCA real automatizado esté habilitado.

# zswap-features.md | Autopilot CEX | 33e971ef7f6e | Autopilot CEX
Autopilot es una infraestructura de automatización en CEX. Está implementada, pero el uso público sigue deshabilitado.

Autopilot no es sinónimo del plan Pilot.

Cuando el recurso usa una credencial de negociación, el retiro debe permanecer deshabilitado.

# zswap-features.md | Laboratório / Bancada | c3989b0e5231 | Banco de pruebas
El Banco de pruebas permite probar estrategias con capital simulado.

La superficie contempla backtests y, en los niveles compatibles, mesas de paper trading en adelante.

El backtest, el paper trading y el resultado simulado no garantizan un desempeño futuro.

# zswap-features.md | Segurança de autenticação | 24d03fa1d696 | Seguridad de la autenticación
La plataforma documenta la autenticación por firma de billetera:

- SIWE para billeteras EVM;
- firma de mensaje para Solana.

Z-SWAP no debe pedir la frase semilla ni la clave privada para la autenticación.

# zswap-features.md | Idiomas | 185ae410bba4 | Idiomas
La aplicación documenta una interfaz en cuatro idiomas:

- inglés;
- portugués de Brasil;
- español;
- chino.

# zswap-features.md | ZION na plataforma | df176bd1d093 | ZION en la plataforma
ZION dentro de la plataforma ayuda a interpretar la información, el contexto de mercado y las herramientas de Z-SWAP.

El ZION de la plataforma y el ZION Community Bot comparten identidad de producto, pero son superficies diferentes. El proveedor de IA, la cuota y la configuración de una no se transfieren automáticamente a la otra.

# zswap-safety-boundary.md | Segurança de carteira | 1b8aa487b0fa | Seguridad de la billetera
ZION nunca debe pedir:

- la frase semilla;
- la frase de recuperación;
- la clave privada;
- la contraseña de la billetera.

Una billetera la controla el usuario. Las firmas deben ocurrir en la billetera del propio usuario.

# zswap-safety-boundary.md | Segurança de CEX | 799410475864 | Seguridad en CEX
Para credenciales de exchange usadas para negociar:

- habilitar solo los permisos necesarios;
- mantener el retiro (withdrawal) deshabilitado;
- nunca publicar una API key, un secret ni una passphrase en un grupo;
- revocar o rotar una credencial si quedó expuesta.

# zswap-safety-boundary.md | Segurança de token e rota | 9e31c494a215 | Seguridad de tokens y rutas
GoPlus, Honeypot.is, los scores y otras señales ayudan en la evaluación previa a la negociación.

No garantizan que:

- un contrato no tenga riesgo;
- un pool no pierda liquidez;
- el precio no se mueva;
- una ruta no falle;
- un token no sea malicioso de una forma todavía no detectada.

# zswap-safety-boundary.md | Regra financeira | f0897f97eaf9 | Regla financiera
ZION no da ninguna garantía de inversión.

Puede explicar el producto, los costos, el funcionamiento y los riesgos, pero no promete ganancias, retorno, valorización, seguridad financiera ni ausencia de pérdidas.

# zswap-status.md | Matriz pública certificada | aa1acacc3b25 | Matriz pública certificada
Disponibles en el alcance público certificado:

- Swap
- ZION
- Banco de pruebas / Workbench
- Paper / Simulation
- Pools
- Dashboard

Parcialmente disponibles:

- Portfolio
- Orders

Autopilot CEX tiene la infraestructura implementada, pero el uso público está deshabilitado. La automatización avanzada sigue en el roadmap.

Rutas y superficies públicas como Bridge, Explorer, CEX, DCA, History, Settings, About, Plans y Enterprise existen en la aplicación, pero la simple existencia de la ruta no amplía el alcance certificado ni prueba la disponibilidad de toda operación posible.

La existencia de la superficie no significa que toda operación, mercado, par, red o integración esté disponible en todo momento.

# zswap-status.md | Beta | 19e2b24bc670 | Beta
Terminal Pro está marcado como beta en el menú actual.

# zswap-status.md | Novas | 423bac71a25d | Nuevas
El menú actual marca como nuevas:

- Orders
- CEX
- DCA
- Banco de pruebas
- Plans
- Dashboard

"New" es una etiqueta de producto, no una garantía de que la función se haya lanzado el mismo día de la conversación.

# zswap-status.md | Soon ou pre-launch | d2813de8a49c | Soon o pre-launch
El producto marca o documenta como futuras o todavía no lanzadas por completo:

- Buy/on-ramp: soon
- OTC: soon
- P2P: soon
- NFT general: soon
- El Panteón / precios de lanzamiento: oferta limitada o de lanzamiento, no disponibilidad sin restricciones
- Launchpad: pre-launch
- Governance: pre-launch
- ZETTA Chain: coming soon

# zswap-status.md | ZION web e ZION Community Bot | 5eeab0fcb18b | ZION web y ZION Community Bot
Existen dos superficies relacionadas, pero diferentes:

- ZION dentro de la plataforma Z-SWAP: inteligencia de producto para análisis y soporte de trading;
- ZION Community Bot en Telegram: seguridad, moderación determinística, soporte y conocimiento de la comunidad.

El proveedor de IA, los límites y la configuración de una superficie no se atribuyen automáticamente a la otra.
