import threading
import os

GPWD = 0
DB_FILE = "fat_db.txt"
lock = threading.Lock()


def leer_registros():
    registros = []
    if not os.path.exists(DB_FILE):
        return registros
    with open(DB_FILE, "r") as f:
        for linea in f:
            linea = linea.strip()
            if linea == "" or linea.startswith("#"):
                continue
            partes = [p.strip() for p in linea.split("|")]
            if len(partes) == 6:
                registros.append({
                    "id":       int(partes[0]),
                    "nombre":   partes[1],
                    "tipo":     partes[2],
                    "padre":    int(partes[3]),
                    "permisos": partes[4],
                    "tamanio":  partes[5]
                })
    return registros


def escribir_registros(registros):
    with open(DB_FILE, "w") as f:
        for r in registros:
            linea = f"{r['id']} | {r['nombre']} | {r['tipo']} | {r['padre']} | {r['permisos']} | {r['tamanio']}\n"
            f.write(linea)


def obtener_siguiente_id(registros):
    if not registros:
        return 0
    return max(r["id"] for r in registros) + 1


def inicializar_fat():
    if not os.path.exists(DB_FILE):
        with open(DB_FILE, "w") as f:
            f.write("0 | / | DIR | -1 | rwx | -\n")
        print("Sistema FAT inicializado correctamente.")
    else:
        print("Sistema FAT cargado correctamente.")


def obtener_ruta_actual():
    global GPWD
    registros = leer_registros()
    ruta = []
    id_actual = GPWD
    while id_actual != -1:
        for r in registros:
            if r["id"] == id_actual:
                if r["nombre"] != "/":
                    ruta.insert(0, r["nombre"])
                id_actual = r["padre"]
                break
        else:
            break
    if not ruta:
        return "/"
    return "/" + "/".join(ruta)


def buscar_por_id(registros, id_buscado):
    for r in registros:
        if r["id"] == id_buscado:
            return r
    return None


def buscar_en_directorio(registros, nombre, padre_id):
    for r in registros:
        if r["nombre"] == nombre and r["padre"] == padre_id:
            return r
    return None


def cmd_mkdir(nombre):
    global GPWD
    with lock:
        registros = leer_registros()
        if buscar_en_directorio(registros, nombre, GPWD):
            print(f"Error: Ya existe '{nombre}' en el directorio actual.")
            return
        nuevo_id = obtener_siguiente_id(registros)
        registros.append({
            "id":       nuevo_id,
            "nombre":   nombre,
            "tipo":     "DIR",
            "padre":    GPWD,
            "permisos": "rwx",
            "tamanio":  "-"
        })
        escribir_registros(registros)
    print(f"Directorio '{nombre}' creado correctamente.")


def cmd_cd(nombre):
    global GPWD
    registros = leer_registros()
    if nombre == "..":
        actual = buscar_por_id(registros, GPWD)
        if actual and actual["padre"] != -1:
            GPWD = actual["padre"]
            print(f"Directorio actual cambiado a: {obtener_ruta_actual()}")
        else:
            print("Ya estás en el directorio raíz.")
        return
    destino = buscar_en_directorio(registros, nombre, GPWD)
    if destino is None:
        print(f"Error: No se encontró el directorio '{nombre}'.")
        return
    if destino["tipo"] != "DIR":
        print(f"Error: '{nombre}' no es un directorio.")
        return
    GPWD = destino["id"]
    print(f"Directorio actual cambiado a: {obtener_ruta_actual()}")


def cmd_touch(nombre):
    global GPWD
    with lock:
        registros = leer_registros()
        if buscar_en_directorio(registros, nombre, GPWD):
            print(f"Error: Ya existe '{nombre}' en el directorio actual.")
            return
        nuevo_id = obtener_siguiente_id(registros)
        registros.append({
            "id":       nuevo_id,
            "nombre":   nombre,
            "tipo":     "FILE",
            "padre":    GPWD,
            "permisos": "rw-",
            "tamanio":  "0"
        })
        escribir_registros(registros)
    print(f"Archivo '{nombre}' creado correctamente.")


def cmd_ls():
    global GPWD
    registros = leer_registros()
    hijos = [r for r in registros if r["padre"] == GPWD]
    if not hijos:
        print("(directorio vacío)")
    else:
        for r in hijos:
            print(r["nombre"])


def cmd_ls_l():
    global GPWD
    registros = leer_registros()
    hijos = [r for r in registros if r["padre"] == GPWD]
    if not hijos:
        print("(directorio vacío)")
        return
    print(f"{'ID':<6} | {'TIPO':<6} | {'PERMISOS':<8} | {'TAMAÑO':<8} | NOMBRE")
    print("-" * 50)
    for r in hijos:
        print(f"{r['id']:<6} | {r['tipo']:<6} | {r['permisos']:<8} | {r['tamanio']:<8} | {r['nombre']}")


def cmd_chmod(permisos, nombre):
    global GPWD
    with lock:
        registros = leer_registros()
        objetivo = buscar_en_directorio(registros, nombre, GPWD)
        if objetivo is None:
            print(f"Error: No se encontró '{nombre}' en el directorio actual.")
            return
        if len(permisos) != 3:
            print("Error: Los permisos deben tener exactamente 3 caracteres (ej: rw-, r--, rwx).")
            return
        objetivo["permisos"] = permisos
        escribir_registros(registros)
    print(f"Permisos de '{nombre}' cambiados a {permisos}.")


def cmd_rm(nombre):
    global GPWD
    with lock:
        registros = leer_registros()
        objetivo = buscar_en_directorio(registros, nombre, GPWD)
        if objetivo is None:
            print(f"Error: No se encontró '{nombre}' en el directorio actual.")
            return
        if objetivo["tipo"] == "DIR":
            print(f"Error: '{nombre}' es un directorio.")
            return
        registros = [r for r in registros if r["id"] != objetivo["id"]]
        escribir_registros(registros)
    print(f"Archivo '{nombre}' eliminado correctamente.")


def crear_archivo_hilo(numero_hilo):
    global GPWD
    nombre = f"hilo_{numero_hilo}.txt"
    print(f"Hilo {numero_hilo} creando archivo {nombre}")
    with lock:
        registros = leer_registros()
        if buscar_en_directorio(registros, nombre, GPWD):
            print(f"Hilo {numero_hilo}: '{nombre}' ya existe.")
            return
        nuevo_id = obtener_siguiente_id(registros)
        registros.append({
            "id":       nuevo_id,
            "nombre":   nombre,
            "tipo":     "FILE",
            "padre":    GPWD,
            "permisos": "rw-",
            "tamanio":  "0"
        })
        escribir_registros(registros)


def cmd_test_hilos():
    print("Iniciando prueba concurrente con hilos...")
    hilos = []
    for i in range(1, 6):
        t = threading.Thread(target=crear_archivo_hilo, args=(i,))
        hilos.append(t)
    for t in hilos:
        t.start()
    for t in hilos:
        t.join()
    print("Todos los hilos finalizaron correctamente.")


def mostrar_bienvenida():
    print("=" * 40)
    print("   SIMULADOR FAT EN PYTHON")
    print("=" * 40)
    print("Comandos disponibles:")
    print("  mkdir <nombre_directorio>")
    print("  cd <nombre_directorio>")
    print("  cd ..")
    print("  touch <nombre_archivo>")
    print("  ls")
    print("  ls -l")
    print("  chmod <permisos> <nombre>")
    print("  rm <nombre_archivo>")
    print("  test_hilos")
    print("  exit")
    print()


def main():
    global GPWD
    inicializar_fat()
    mostrar_bienvenida()
    print(f"Directorio actual: {obtener_ruta_actual()}")
    print()

    while True:
        try:
            entrada = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSaliendo del simulador FAT...")
            break

        if entrada == "":
            continue

        partes = entrada.split()
        comando = partes[0]

        if comando == "exit":
            print("Saliendo del simulador FAT...")
            break
        elif comando == "mkdir":
            if len(partes) < 2:
                print("Uso: mkdir <nombre_directorio>")
            else:
                cmd_mkdir(partes[1])
        elif comando == "cd":
            if len(partes) < 2:
                print("Uso: cd <nombre_directorio> o cd ..")
            else:
                cmd_cd(partes[1])
        elif comando == "touch":
            if len(partes) < 2:
                print("Uso: touch <nombre_archivo>")
            else:
                cmd_touch(partes[1])
        elif comando == "ls":
            if len(partes) == 2 and partes[1] == "-l":
                cmd_ls_l()
            else:
                cmd_ls()
        elif comando == "chmod":
            if len(partes) < 3:
                print("Uso: chmod <permisos> <nombre>")
            else:
                cmd_chmod(partes[1], partes[2])
        elif comando == "rm":
            if len(partes) < 2:
                print("Uso: rm <nombre_archivo>")
            else:
                cmd_rm(partes[1])
        elif comando == "test_hilos":
            cmd_test_hilos()
        else:
            print(f"Comando no reconocido: '{comando}'")


if __name__ == "__main__":
    main()
