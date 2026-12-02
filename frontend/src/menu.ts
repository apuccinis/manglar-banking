// Menú según el rol: cada opción exige un permiso (los permisos por rol vienen del backend).
// Los grupos simulan los canales de entrada del diagrama general: portal del cliente, oficina y backoffice.

// `descripcion` es solo texto de apoyo para la pantalla de Inicio.
export type OpcionMenu = { ruta: string; etiqueta: string; permiso: string | null; grupo: string; descripcion?: string }

export const MENU: OpcionMenu[] = [
  { ruta: '/', etiqueta: 'Inicio', permiso: null, grupo: 'General' },
  // Portal web / app / portal empresarial
  { ruta: '/mis-productos', etiqueta: 'Mis productos', permiso: 'VER_PRODUCTOS_PROPIOS', grupo: 'Portal del cliente', descripcion: 'Saldos de cuentas, CDT y créditos' },
  { ruta: '/abrir-cuenta', etiqueta: 'Abrir cuenta', permiso: 'VER_PRODUCTOS_PROPIOS', grupo: 'Portal del cliente', descripcion: 'Ahorros o corriente, activa de inmediato' },
  { ruta: '/transferencias', etiqueta: 'Transferencias', permiso: 'OPERAR_CANAL_DIGITAL', grupo: 'Portal del cliente', descripcion: 'Entre cuentas Manglar o a otros bancos por ACH' },
  { ruta: '/pagos', etiqueta: 'Pagos PSE', permiso: 'OPERAR_CANAL_DIGITAL', grupo: 'Portal del cliente', descripcion: 'Servicios y comercios desde tu cuenta' },
  { ruta: '/cdt', etiqueta: 'Constituir CDT', permiso: 'VER_PRODUCTOS_PROPIOS', grupo: 'Portal del cliente', descripcion: 'Ahorro a plazo fijo con tasa según el plazo' },
  { ruta: '/credito/solicitar', etiqueta: 'Solicitar crédito', permiso: 'VER_PRODUCTOS_PROPIOS', grupo: 'Portal del cliente', descripcion: 'Simula la cuota y radica la solicitud' },
  // Oficinas y cajas
  { ruta: '/clientes', etiqueta: 'Clientes', permiso: 'VER_CLIENTES', grupo: 'Oficina', descripcion: 'Buscar clientes y abrir su ficha' },
  { ruta: '/clientes/nuevo', etiqueta: 'Vincular cliente', permiso: 'GESTIONAR_CLIENTES', grupo: 'Oficina', descripcion: 'Validación en listas y expediente KYC' },
  { ruta: '/caja', etiqueta: 'Caja', permiso: 'OPERAR_CAJA', grupo: 'Oficina', descripcion: 'Consignaciones y retiros en efectivo' },
  { ruta: '/simulador', etiqueta: 'Simulador de crédito', permiso: 'GESTIONAR_CLIENTES', grupo: 'Oficina', descripcion: 'Cuota fija y tabla de amortización' },
  // Backoffice
  { ruta: '/creditos', etiqueta: 'Bandeja de créditos', permiso: 'EVALUAR_CREDITO', grupo: 'Colocación', descripcion: 'Evaluar, aprobar y desembolsar solicitudes' },
  { ruta: '/cartera', etiqueta: 'Cartera y cobranza', permiso: 'GESTIONAR_CARTERA', grupo: 'Colocación', descripcion: 'Créditos en mora y recordatorios de pago' },
  { ruta: '/tablero', etiqueta: 'Tablero BI', permiso: 'VER_BI', grupo: 'Control y analítica', descripcion: 'Captación, colocación y riesgo del día' },
  { ruta: '/contabilidad', etiqueta: 'Contabilidad', permiso: 'VER_CONTABILIDAD', grupo: 'Control y analítica', descripcion: 'Balance de prueba y libro diario' },
  { ruta: '/alertas', etiqueta: 'Alertas de riesgo', permiso: 'GESTIONAR_RIESGOS', grupo: 'Control y analítica', descripcion: 'Alertas de AML, fraude y crédito por atender' },
  { ruta: '/auditoria', etiqueta: 'Auditoría', permiso: 'VER_AUDITORIA', grupo: 'Control y analítica', descripcion: 'Registro de eventos y verificación de la cadena' },
  { ruta: '/reportes', etiqueta: 'Informes regulatorios', permiso: 'GENERAR_REPORTES', grupo: 'Gobierno y seguridad', descripcion: 'Informes para Superfinanciera y DIAN' },
  { ruta: '/usuarios', etiqueta: 'Usuarios y roles', permiso: 'GESTIONAR_USUARIOS', grupo: 'Gobierno y seguridad', descripcion: 'Altas, roles y desactivación de usuarios' },
  { ruta: '/plataforma', etiqueta: 'Infraestructura y canales', permiso: 'ADMINISTRAR_INFRAESTRUCTURA', grupo: 'Gobierno y seguridad', descripcion: 'Estado del sistema, canales, respaldos y cierre' },
]
