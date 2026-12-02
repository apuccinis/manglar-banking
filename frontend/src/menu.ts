// Menú según el rol: cada opción exige un permiso (los permisos por rol vienen del backend).
// Los grupos simulan los canales de entrada del diagrama general: portal del cliente, oficina y backoffice.

export type OpcionMenu = { ruta: string; etiqueta: string; permiso: string | null; grupo: string }

export const MENU: OpcionMenu[] = [
  { ruta: '/', etiqueta: 'Inicio', permiso: null, grupo: 'General' },
  // Portal web / app / portal empresarial
  { ruta: '/mis-productos', etiqueta: 'Mis productos', permiso: 'VER_PRODUCTOS_PROPIOS', grupo: 'Portal del cliente' },
  { ruta: '/abrir-cuenta', etiqueta: 'Abrir cuenta', permiso: 'VER_PRODUCTOS_PROPIOS', grupo: 'Portal del cliente' },
  { ruta: '/transferencias', etiqueta: 'Transferencias', permiso: 'OPERAR_CANAL_DIGITAL', grupo: 'Portal del cliente' },
  { ruta: '/pagos', etiqueta: 'Pagos PSE', permiso: 'OPERAR_CANAL_DIGITAL', grupo: 'Portal del cliente' },
  { ruta: '/cdt', etiqueta: 'Constituir CDT', permiso: 'VER_PRODUCTOS_PROPIOS', grupo: 'Portal del cliente' },
  { ruta: '/credito/solicitar', etiqueta: 'Solicitar crédito', permiso: 'VER_PRODUCTOS_PROPIOS', grupo: 'Portal del cliente' },
  // Oficinas y cajas
  { ruta: '/clientes', etiqueta: 'Clientes', permiso: 'VER_CLIENTES', grupo: 'Oficina' },
  { ruta: '/clientes/nuevo', etiqueta: 'Vincular cliente', permiso: 'GESTIONAR_CLIENTES', grupo: 'Oficina' },
  { ruta: '/caja', etiqueta: 'Caja', permiso: 'OPERAR_CAJA', grupo: 'Oficina' },
  { ruta: '/simulador', etiqueta: 'Simulador de crédito', permiso: 'GESTIONAR_CLIENTES', grupo: 'Oficina' },
  // Backoffice
  { ruta: '/creditos', etiqueta: 'Bandeja de créditos', permiso: 'EVALUAR_CREDITO', grupo: 'Colocación' },
  { ruta: '/cartera', etiqueta: 'Cartera y cobranza', permiso: 'GESTIONAR_CARTERA', grupo: 'Colocación' },
  { ruta: '/tablero', etiqueta: 'Tablero BI', permiso: 'VER_BI', grupo: 'Control y analítica' },
  { ruta: '/contabilidad', etiqueta: 'Contabilidad', permiso: 'VER_CONTABILIDAD', grupo: 'Control y analítica' },
  { ruta: '/alertas', etiqueta: 'Alertas de riesgo', permiso: 'GESTIONAR_RIESGOS', grupo: 'Control y analítica' },
  { ruta: '/auditoria', etiqueta: 'Auditoría', permiso: 'VER_AUDITORIA', grupo: 'Control y analítica' },
  { ruta: '/reportes', etiqueta: 'Informes regulatorios', permiso: 'GENERAR_REPORTES', grupo: 'Gobierno y seguridad' },
  { ruta: '/usuarios', etiqueta: 'Usuarios y roles', permiso: 'GESTIONAR_USUARIOS', grupo: 'Gobierno y seguridad' },
  { ruta: '/plataforma', etiqueta: 'Infraestructura y canales', permiso: 'ADMINISTRAR_INFRAESTRUCTURA', grupo: 'Gobierno y seguridad' },
]
