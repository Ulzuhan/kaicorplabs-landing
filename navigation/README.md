# Navegación de KaiCorp · 0.3.0

La cabecera se mantiene en `Header.tsx`. La lógica de tema, teclado y preferencias se mantiene en `nav.ts`. TripPanel recibe esa fuente TypeScript y los demás consumidores con scripts reciben su compilación como script clásico. Usa el catálogo de `../catalog.json` y las traducciones de `../content`. La marca activa y los destinos los resuelve cada aplicación. Las entradas del selector conservan el orden del catálogo. El identificador de Account se declara en `account_id`. StatusDrop abre el panel de usuario en `/app` mediante `app_path`. El enlace de estado del sistema siempre conserva la raíz pública, incluso con una sesión activa.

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
export KC_TOOLS='{"trippanel":"../../trippanel","tabup":"../../tabup","secretdrop":"../../secretdrop","qr-forge":"../../qr-forge","pixelforge":"../../pixelforge","linkup":"../../linkup","statusdrop":"../../statusdrop","oneleft":"../../oneleft","games":"../../kaicorp-games"}'
npm run check -- --runtime-only
```

Para una actualización ordinaria usa `npm run build -- --runtime-only`. Reserva la generación completa para incorporar un producto nuevo o revisar expresamente sus adaptadores, plantillas y catálogos. El modo completo escribe la plantilla base y puede sustituir cambios propios de la aplicación. Un destino omitido conserva su versión. Ejecutar después la compilación web propia de cada consumidor antes de construir su binario de Go.

- Las cinco aplicaciones React reciben `src/suite` o `web/src/suite`. TripPanel sirve los recursos desde `web/kc` con su lista de rutas permitidas. El contenedor HTML identifica la aplicación mediante `data-kc-host`.
- OneLeft y Games montan `Switcher` y `Preferences` de `Header.tsx` desde `Embedded.tsx`. Mantienen su barra de producto, sus acciones y el control del estado en React. El generador utiliza `src/suite` y `public` para OneLeft, y `suite` y `web` para Games. El paquete se compila dentro de cada herramienta.
- LinkUp recibe una plantilla de Go con las acciones separadas en `suite-actions` y los textos conmutables en el navegador. El cambio de idioma mantiene el documento y los datos del formulario.
- StatusDrop integra cuatro fragmentos HTML y sus recursos en el binario. Sus opciones de idioma y apariencia usan enlaces nativos. La vista pública funciona sin scripts.
- Arveil genera la portada, la instalación, la privacidad y el sitemap en los cuatro idiomas desde `arveil/`. Los datos de descarga proceden del anuncio de versión local y se contrastan con las rutas de nginx. El tema es nativo y se selecciona por página. Solo los tres enlaces de aplicación cargan el script local de apertura. Mantienen sus rutas sin redirecciones y quedan fuera del sitemap.

## Cambios

Actualizar la versión del paquete y el atributo `data-kc-version` en cada entrega. Regenerar las copias y probar en inglés, español, francés y alemán. Mantener los enlaces a archivos, invitados y contenidos compartidos libres de parámetros de preferencias. En cada destino, comprobar que el menú funciona con teclado, que el foco vuelve al disparador y que los enlaces conservan el contexto local.

## Preferencias entre herramientas

Las herramientas alojadas, Labs y Account comparten dos valores de presentación en el dominio kaicorplabs.com. `kc_ui_lang` admite en, es, fr y de. `kc_ui_theme` admite light, dark y system. Son preferencias de 180 días con Secure y SameSite=Lax. No identifican a nadie ni participan en la autorización. Las cookies de sesión mantienen su ámbito original. En instalaciones independientes se conservan los ajustes locales. La revisión en 127.0.0.1, puertos 4360–4368, usa nombres separados y duración de sesión.

Un idioma explícito tiene prioridad. La raíz de Labs recupera el último idioma y los enlaces localizados mantienen su idioma. El tema sigue al sistema hasta que la persona elige otro. Account y TripPanel leen el idioma al generar la página en Go.

Para sincronizar solo esta actualización, configura KC_ACCOUNT, KC_DOCDROP y KC_TOOLS con los destinos elegidos y ejecuta `npm run build -- --runtime-only` y `npm run check -- --runtime-only`. Así se conservan los adaptadores de idioma y las plantillas de producto ya personalizadas. Comprueba los valores admitidos, el aislamiento de otros dominios y la preferencia del sistema con `npm test`. La propiedad opcional `center` mantiene los controles propios de la aplicación, como el buscador de DocDrop, fuera del menú móvil. En LinkUp, `linkupBootstrap` conserva el idioma de `/settings`. StatusDrop incluye sus fragmentos nativos. Sus enlaces y los de Arveil trasladan los ajustes de presentación mediante direcciones del catálogo. En Arveil la selección del tema dura una página. La apariencia inicial sigue al sistema.

En copias de trabajo temporales con los once destinos externos, ejecuta dos veces la sincronización y comprueba con `npm run check -- --runtime-only` que el resultado se mantiene. Revisa los cambios de cada repositorio. Ejecuta al menos la comprobación de tipos y la compilación de los clientes React antes de publicar. En DocDrop comprueba que el buscador se renderiza una sola vez, y en LinkUp que Ajustes guarda el idioma sin perder el formulario.

## Comprobaciones por producto

- Con JavaScript, `Ctrl+K` o `⌘K` alterna el selector desde la página. No interviene al escribir, componer texto o utilizar un diálogo modal. Las flechas, Inicio y Fin recorren las aplicaciones. Escape devuelve el foco al control que abrió el panel.
- Arveil y StatusDrop usan un panel nativo. El navegador permite abrirlo, cerrarlo y recorrerlo con Tab incluso sin scripts. Arveil expone únicamente la variante visible de cada destino según el tema. Comprobar que se ven diez productos y tres accesos inferiores.
- En Account y LinkUp, la generación con `--runtime-only` actualiza la versión y la indicación del atajo en las plantillas existentes. Comprueba que las acciones desplegables y las condiciones del servidor permanecen intactas.
- Probar los enlaces normales y la opción de copiar. Solo las rutas de navegación admitidas reciben ajustes. Un enlace a un recurso privado, una URL firmada o una devolución de OAuth debe conservarse intacto. OneLeft, Games y el estado público quedan fuera del inicio de sesión automático del selector.

La K se mantiene en `landing/assets/studio/k-ribbon-v1.svg` y su animación en `navigation/ribbon.css`. El generador sincroniza la misma ilustración y el movimiento con Account. Si se modifica la forma, cambia la versión del nombre del recurso y las referencias a la máscara.
