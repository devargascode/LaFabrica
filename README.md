# LaFabrica
## Oficio en Práctica

Requiere Python 3.9 o posterior. Desde este directorio:

    python3 build.py
    python3 -m http.server 3000 --directory dist

El catálogo está en catalog.py. El generador produce HTML por herramienta y país, más queue.json con borradores para vídeo. Configurar SITE_URL con el origen HTTPS definitivo genera sitemap y enlaces canónicos. Publicar solo dist/. La fotografía de portada procede de https://images.unsplash.com/photo-1486427944299-d1955d23e34d.

### Hotmart

Una vez aprobada la afiliación, crear offers.local.json con un objeto que asocie la ruta concreta a su HotLink oficial. Ejemplo de clave: /reposteria/mx/precio-por-pedido/. Volver a generar la web. Las credenciales de Hotmart no son necesarias para dirigir compras por enlace. La conciliación de ventas queda para la siguiente fase.

### Zernio

Conectar las cuentas sociales de repostería en Zernio. Guardar ZERNIO_API_KEY y ZERNIO_INSTAGRAM_ID o ZERNIO_YOUTUBE_ID en las variables privadas del proceso. Elegir el id de queue.json y una URL HTTPS del vídeo vertical terminado. El comando prepara el cuerpo de la petición:

    python3 social.py ID --video URL

Añadir --draft para guardar el borrador en Zernio. La programación se puede completar en su panel. Contrato: https://docs.zernio.com/v2/posts/create-post.md

## Panel de administración

Ejecuta `python3 admin.py` y abre http://127.0.0.1:3001/admin/ en la misma máquina. El proceso también sirve la vista previa de la web. El panel está reservado al equipo local y sus usuarios de confianza. Mantén este puerto privado. ADMIN_PORT permite elegir otro puerto.

Desde el panel se pueden generar herramientas a partir de las cuatro fórmulas del catálogo, elegir versiones nacionales, desarrollar las ideas iniciales, regenerar HTML y guiones, asignar HotLinks y producir vídeos MP4 verticales con capturas reales de la herramienta. El vídeo requiere Playwright para Python, Chromium y FFmpeg. Los vídeos quedan en dist/reels y se pueden previsualizar desde el catálogo. Para enviarlos a Zernio como borradores, usa su URL HTTPS tras alojarlos y configura las variables del apartado anterior.

El catálogo personalizado y el historial se conservan en factory.local.json y factory-history.local.json. Guarda estos archivos junto con offers.local.json al trasladar la fábrica. Solo dist se despliega públicamente.

El modo por lotes genera hasta dos ideas iniciales por ciclo y se detiene al agotar la cola. El modo automático repite el ciclo cada minuto mientras el servidor está activo. El CSV de páginas de Search Console se puede pegar en el panel para priorizar las plantillas con más clics. Cada importación sustituye la instantánea anterior.
También admite CSV de consultas y clics. La fábrica extrae tamaños de pedido de cupcakes, número de invitados y diámetros de moldes para incorporar ejemplos de cálculo concretos, elimina duplicados y conserva las ideas en factory-ideas.local.json.

## Gitflow y Cloudflare Pages Free

La rama de producción es `main`. Integra cada `feature/*` en `develop`. Abre `release/*` desde `develop`, valida el catálogo y fusiona la release en `main` y de vuelta en `develop`. Etiqueta el commit de producción como `vX.Y.Z`. Los arreglos urgentes salen de `main` en `hotfix/*` y vuelven a ambas ramas.

En Cloudflare, crea un proyecto **Workers & Pages → Pages → Connect to Git**, selecciona este repositorio y configura:

| Campo | Valor |
|---|---|
| Rama de producción | main |
| Rama de previsualización recomendada | develop |
| Framework | None |
| Comando de compilación | python3 build.py |
| Directorio de salida | dist |
| Directorio raíz | raíz del repositorio |

El proyecto sirve archivos estáticos bajo el plan Free. El panel Python, su estado privado y el renderizado de vídeo se ejecutan localmente. Para usar un dominio estable en los enlaces canónicos y el sitemap, define SITE_URL en producción con el origen HTTPS asignado al proyecto. Las vistas previas de ramas llevan una directiva noindex.

Para promover cambios hechos en el panel, ejecuta `python3 scripts/export_catalog.py` en tu rama de trabajo y revisa el diff de `publication/`. Cloudflare reconstruye desde esas dos configuraciones versionadas. El historial, los CSV y las credenciales se mantienen fuera del repositorio. Los vídeos generados localmente se gestionan por separado.
