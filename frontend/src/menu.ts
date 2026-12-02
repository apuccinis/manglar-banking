// Menú según el rol: cada opción exige un permiso (los permisos por rol vienen del backend).
// Los grupos simulan los canales de entrada del diagrama general: portal del cliente, oficina y backoffice.

export type OpcionMenu = { ruta: string; etiqueta: string; permiso: string | null; grupo: string }

export const MENU: OpcionMenu[] = [
  { ruta: '/', etiqueta: 'Inicio', permiso: null, grupo: 'General' },
]
