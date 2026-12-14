# Navegación de KaiCorp · 0.2.0

La cabecera se mantiene en `Header.tsx`. La lógica de tema, teclado y preferencias se mantiene en `nav.ts`. TripPanel recibe esa fuente TypeScript y los demás consumidores con scripts reciben su compilación como script clásico. Usa el catálogo de `../catalog.json` y las traducciones de `../content`. La marca activa y los destinos los resuelve cada aplicación. Las entradas del selector conservan el orden del catálogo. El identificador de Account se declara en `account_id`. Estado se enlaza al pie del selector.

## Generar y comprobar

Desde este directorio, con Node y npm instalados, ejecutar `npm ci`, `npm run build` y `npm run check`. Después ejecutar `python3 scripts/build-site.py --write` desde la raíz de Labs. Comprobar con `python3 scripts/build-site.py --check` y `python3 scripts/check-assets.py`.

El generador actualiza Labs y las páginas informativas de Arveil. Los destinos en otros repositorios son opcionales. Para sincronizar copias locales ya adaptadas, definir `KC_ACCOUNT` y `KC_DOCDROP` con las rutas a sus raíces antes de ejecutar los comandos. El modo `check` compila el componente en el directorio de trabajo temporal y falla si detecta diferencias en las copias de destino.

| Destino | Archivos generados |
| --- | --- |
| Labs | `scripts/header.html`, `landing/assets/nav.css` y `landing/assets/nav.js` |
| Account | Bloque delimitado en `layout.html`, `internal/web/navigation.json` y recursos `nav` en `static` |
| DocDrop | `src/navigation/{Header.tsx,catalog.json,nav.css,nav.js}` y recursos en `public/kc` |

Labs y Account reciben HTML de React en la compilación. Python y Go sustituyen los destinos y las acciones de cada sitio. DocDrop monta la cabecera en React y Go sirve el resultado. La instalación final de cada aplicación contiene sus propios recursos.

## Herramientas

`KC_TOOLS` admite un objeto JSON de identificadores y rutas a repositorios. Las rutas relativas parten de este directorio. Para comprobar una copia con la distribución habitual de repositorios hermanos, usar estos comandos.

```sh
export KC_TOOLS='{"trippanel":"../../trippanel","tabup":"../../tabup","secretdrop":"../../secretdrop","qr-forge":"../../qr-forge","pixelforge":"../../pixelforge","linkup":"../../linkup","statusdrop":"../../statusdrop"}'
npm run check
```

Ejecutar `npm run build` para actualizar las copias elegidas. Un destino omitido conserva su versión. Ejecutar después la compilación web propia de cada consumidor antes de construir su binario de Go.

- Las cinco aplicaciones React reciben `src/suite` o `web/src/suite`. TripPanel sirve los recursos desde `web/kc` con su lista de rutas permitidas. El contenedor HTML identifica la aplicación mediante `data-kc-host`.
- LinkUp recibe una plantilla de Go con las acciones separadas en `suite-actions` y los textos conmutables en el navegador. El cambio de idioma mantiene el documento y los datos del formulario.
- StatusDrop integra cuatro fragmentos HTML y sus recursos en el binario. Sus opciones de idioma y apariencia usan enlaces nativos. La vista pública funciona sin scripts.
- Arveil mantiene las páginas en español e inglés. Las variantes francesa y alemana se regeneran con el cuerpo en inglés y `noindex`. La selección visual de tema es propia de cada página. Los enlaces para abrir la aplicación conservan su plantilla específica.

## Cambios

Actualizar la versión del paquete y el atributo `data-kc-version` en cada entrega. Regenerar las copias y probar en inglés, español, francés y alemán. Mantener los enlaces a archivos, invitados y contenidos compartidos libres de parámetros de preferencias. En cada destino, comprobar que el menú funciona con teclado, que el foco vuelve al disparador y que los enlaces conservan el contexto local.
