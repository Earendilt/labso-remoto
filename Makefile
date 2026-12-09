# Atajos para LabSO Remoto.  Uso: make <objetivo>

.PHONY: ayuda construir arrancar detener logs pruebas experimentos analizar manual desarrollo

ayuda:
	@echo "make construir     Construye la imagen Docker"
	@echo "make arrancar      Arranca el laboratorio en http://localhost:8000"
	@echo "make detener       Detiene el contenedor"
	@echo "make logs          Muestra el registro del servidor"
	@echo "make manual        Actividad 1: hola mundo a mano en las 4 arquitecturas (dentro del contenedor)"
	@echo "make pruebas       Validación funcional (servidor arrancado)"
	@echo "make experimentos  E1, E2 y E3 con 30 repeticiones + análisis"
	@echo "make analizar      Solo regenera resultados/resumen.md y las gráficas"
	@echo "make desarrollo    Servidor Flask local sin Docker (solo x86-64, sin aislamiento)"

construir:
	docker compose build

arrancar:
	docker compose up -d --build
	@echo "Abre http://localhost:8000"

detener:
	docker compose down

logs:
	docker compose logs -f

manual:
	docker run --rm --entrypoint bash -v "$(CURDIR)/scripts:/scripts:ro" labso-remoto /scripts/prueba_manual.sh

pruebas:
	python3 pruebas/test_funcional.py

experimentos:
	cd experimentos && python3 e1_sobrecarga.py && python3 e2_respuesta.py && \
		python3 e3_carga.py --contenedor labso-remoto && python3 analizar.py

analizar:
	cd experimentos && python3 analizar.py

desarrollo:
	cd app && python3 app.py
