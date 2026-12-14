# Navegación de KaiCorp · 0.1.0

La cabecera se mantiene en `Header.tsx`. Usa el catálogo de `../catalog.json` y las traducciones de `../content`. La marca activa y los destinos los resuelve cada aplicación. Las entradas del selector conservan el orden del catálogo. El identificador de Account se declara en `account_id`. Estado se enlaza al pie del selector.

## Generar y comprobar

Desde este directorio, con Node y npm instalados, ejecutar `npm ci`, `npm run build` y `npm run check`. Después ejecutar `python3 scripts/build-site.py --write` desde la raíz de Labs. Comprobar con `python3 scripts/build-site.py --check` y `python3 scripts/check-assets.py`.

El generador solo actualiza Labs si no se indican los otros repositorios. Para sincronizar copias locales ya adaptadas, definir `KC_ACCOUNT` y `KC_DOCDROP` con las rutas a sus raíces antes de ejecutar los comandos. El modo `check` compila el componente en el directorio de trabajo temporal y falla si detecta diferencias en las copias de destino.

| Destino | Archivos generados |
| --- | --- |
| Labs | `scripts/header.html`, `landing/assets/nav.css` y `landing/assets/nav.js` |
| Account | Bloque delimitado en `layout.html`, `internal/web/navigation.json` y recursos `nav` en `static` |
| DocDrop | `src/navigation/{Header.tsx,catalog.json,nav.css,nav.js}` y recursos en `public/kc` |

Labs y Account reciben HTML de React en la compilación. Python y Go sustituyen los destinos y las acciones de cada sitio. DocDrop monta la cabecera en React y Go sirve el resultado. La instalación final de cada aplicación contiene sus propios recursos.

## Cambios

Actualizar la versión del paquete y el atributo `data-kc-version` en cada entrega. Regenerar las copias y probar en inglés, español, francés y alemán. Mantener los enlaces a archivos, invitados y contenidos compartidos libres de parámetros de preferencias. En cada destino, comprobar que el menú funciona con teclado, que el foco vuelve al disparador y que los enlaces conservan el contexto local.
