type ModuleRegistrar = () => void;

export function registerDefaultModuleExtensions(registrars: readonly ModuleRegistrar[]) {
  for (const registerModule of registrars) {
    try {
      registerModule();
    } catch {
      continue;
    }
  }
}
