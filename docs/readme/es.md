# Baitmark

[English](../../README.md) · [한국어](ko.md) · [简体中文](zh-CN.md) · **Español** · [Русский](ru.md) · [日本語](ja.md)

<a href="https://www.npmjs.com/package/steem-baitmark"><picture><source type="image/svg+xml" srcset="../assets/npm-version.svg"><img src="../assets/npm-package.png" alt="Descargar en npm (v0.1.1)" width="112" height="24"></picture></a> · [Notificar un falso positivo](https://github.com/tiger-dreams/steem-baitmark/issues/new)

Si se bloqueó un enlace legítimo, abre una incidencia en GitHub. Describe el motivo e incluye la huella SHA-256 si la tienes. No publiques enlaces sospechosos activos, claves privadas ni datos personales.

Baitmark mantiene una lista versionada de **huellas SHA-256 de URL exactas**, revisadas, para enlaces de phishing de criptomonedas detectados en comentarios públicos de Steem. Steem es la fuente; el engaño puede dirigirse a cualquier moneda, cartera o servicio. Esta no es una lista oficial de Steem, Steemit ni [PhishDestroy](https://github.com/phishdestroy/destroylist).

## Uso de los datos

| Archivo | Contenido |
| --- | --- |
| [comment-reviewed-url-sha256.txt](../../data/comment-reviewed-url-sha256.txt) | Huellas confirmadas, ordenadas, una por línea en hexadecimal minúsculo. |
| [reviews.json](../../data/reviews.json) | Huella, fecha de revisión, estado y motivo. Las entradas sospechosas y retiradas no se incluyen en la lista confirmada. |
| [manifest.json](../../data/manifest.json) | Versión, número de entradas y suma de comprobación del archivo. La suma no es una firma. |
| [Notas de cobertura](../coverage.md) | Alcance y cifras de muestreos anteriores; no es un panel en tiempo real. |

```sh
npm install steem-baitmark
```

El paquete npm contiene los datos revisados, el manifiesto, el README y los metadatos del paquete. No incluye el escáner, informes de candidatos, código ejecutable ni dependencias. Cada huella corresponde a **una única URL normalizada**, no a todo el dominio ni al autor. La ausencia de coincidencias no demuestra que un enlace sea seguro.

Para comparar una URL HTTP(S), pasa a minúsculas el esquema y el nombre de host ASCII. Quita los puntos finales del host, el puerto predeterminado (HTTP 80, HTTPS 443) y el fragmento. Si no hay ruta, usa `/`. Conserva la ruta y la consulta codificadas tal cual, incluso el signo de consulta vacío. Calcula el SHA-256 de la cadena UTF-8 y compara el hexadecimal en minúsculas. Aplica las [pruebas de normalización](../../tests/test_catalog.py) para descartar URL ambiguas.

## Escaneo y revisión

El escáner lee en orden los bloques de Steem cuya confirmación es definitiva mediante el índice público SteemWorld SDS. Usa nodos RPC públicos de Steem preconfigurados para consultar los metadatos y el texto actual. Solo cuenta las operaciones de las publicaciones principales, sin analizar su texto. Examina las escrituras de comentarios a cualquier nivel, incluidos los comentarios nuevos en hilos antiguos y las ediciones. Si una edición viene como parche, examina los fragmentos añadidos y de contexto que contiene, e intenta recuperar el comentario actual de Steem. Los fragmentos pueden carecer de contexto o mostrar solo parte de un enlace. Si ya no está disponible o volvió a cambiar, no se reconstruye el contenido histórico exacto. Solo lee datos públicos de la cadena; nunca abre ni resuelve las URL de los comentarios.

Se necesita Python 3.9 o posterior. Solo se utiliza la biblioteca estándar.

```sh
python3 -m unittest discover -s tests
review_dir="$(mktemp -d)"
python3 tools/block_scan.py --out "$review_dir/first.json"
# En el siguiente escaneo, sustituye BLOCK por last_scanned_block del informe correcto.
python3 tools/block_scan.py --after BLOCK --out "$review_dir/next.json"
```

Sin `--after`, el primer escaneo empieza en las últimas 24 horas de bloques confirmados. Puedes limitar el final a un bloque confirmado con `--through BLOCK`. Cada ejecución tiene un límite; si quedan bloques, continúa desde `last_scanned_block` del informe correcto. Guarda los informes fuera del repositorio y actualiza el punto de control solo después de procesar un informe completo y sin saltos. Si falla una consulta, reintenta desde el punto anterior. El comando anterior, `tools/catalog.py scan`, sigue disponible para muestrear publicaciones recientes, no para cubrir rangos de bloques.

Los candidatos **no son casos confirmados de phishing**. Un airdrop falso, una solicitud de conexión de cartera o contraseña, o una diferencia entre la dirección visible y la real justifican una revisión. Los acortadores, el alojamiento compartido, los nombres parecidos y la reputación del autor no constituyen pruebas. Solo se añaden huellas respaldadas por evidencias fiables; los falsos positivos y las entradas retiradas se marcan como `removed`. El escáner no publica ni bloquea nada automáticamente. No puede inspeccionar formatos de URL no compatibles, contenido no disponible ni el comportamiento del sitio de destino.

## Mantenimiento del paquete

Tras revisar una entrada, actualiza `data/reviews.json`, vuelve a generar la lista y verifica el paquete:

```sh
python3 tools/catalog.py export
python3 tools/catalog.py export --check
python3 tools/npm_bundle.py --write
python3 -m unittest discover -s tests
npm pack --dry-run --ignore-scripts
```

Publica solo si cambian los datos revisados. Sube la versión del paquete antes de generar el manifiesto, incorpora el commit revisado y envía su etiqueta `npm-v<versión>`. La ejecución manual del [flujo de publicación](../../.github/workflows/publish-npm.yml) solo valida. Se usa [npm Trusted Publishing](https://docs.npmjs.com/trusted-publishers/) sin guardar un token permanente. La versión 0.1.1 de npm sirvió para verificar la publicación automática y contiene las mismas dos entradas revisadas que la 0.1.0.

El escáner, la documentación y las huellas revisadas de Baitmark se publican bajo la [licencia MIT](../../LICENSE). Los metadatos de licencia de npm se actualizarán con la próxima publicación de datos.
