import streamlit as st
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import numpy as np
import streamlit.components.v1 as components

# Configuración de la página
st.set_page_config(page_title="Simulador de Paletizado", layout="wide")

st.title("🏭 Simulador de Línea de Empaque & Paletizado")
st.markdown("""
Esta herramienta simula el flujo de bolsas desde la producción hasta el robot paletizador.
**Instrucciones:** Ajusta los valores en el menú de la izquierda y la simulación se actualizará automáticamente.
""")

# ==========================================
# 🎛️ BARRA LATERAL (CONTROLES)
# ==========================================
st.sidebar.header("1. Configuración de la Línea")

# Medidas de las cintas
L_entrada = st.sidebar.number_input("Largo Cinta Entrada (m)", value=5.0)
L_separadora = st.sidebar.number_input("Largo Cinta Separadora (m)", value=1.2)
L_balanza = st.sidebar.number_input("Largo Cinta Balanza (m)", value=1.5)
L_salida = st.sidebar.number_input("Largo Cinta Salida (m)", value=5.0)

st.sidebar.header("2. Datos de Producción")
largo_bolsa_m = st.sidebar.number_input("Largo de la Bolsa (m)", value=0.8)
distancia_entre_bolsas_m = st.sidebar.number_input("Espacio entre bolsas (m)", value=0.5)
texto_logo = st.sidebar.text_input("Texto en bolsa", value="HARINA")

st.sidebar.header("3. Mecánica (Motor)")
rpm_motor = st.sidebar.number_input("RPM Motor", value=1450)
diametro_rodillo_mm = st.sidebar.number_input("Diámetro Rodillo (mm)", value=160)

st.sidebar.header("4. Reductores (Velocidad)")
st.sidebar.info("Mayor número = Más lento")
reductor_1 = st.sidebar.number_input("Reductor Entrada", value=40.0)
reductor_2 = st.sidebar.number_input("Reductor Separadora", value=30.0)
reductor_3 = st.sidebar.number_input("Reductor Balanza", value=25.0)
reductor_4 = st.sidebar.number_input("Reductor Salida", value=40.0)

# ==========================================
# 🧠 CÁLCULOS FÍSICOS
# ==========================================
perimetro_rodillo_m = (np.pi * diametro_rodillo_mm) / 1000

def calcular_velocidad(reductor):
    if reductor == 0: return 0
    rpm_salida = rpm_motor / reductor
    return (rpm_salida * perimetro_rodillo_m) / 60

v1 = calcular_velocidad(reductor_1)
v2 = calcular_velocidad(reductor_2)
v3 = calcular_velocidad(reductor_3)
v4 = calcular_velocidad(reductor_4)

# Métricas en la parte superior
col1, col2, col3, col4 = st.columns(4)
col1.metric("Vel. Entrada", f"{v1:.2f} m/s")
col2.metric("Vel. Separadora", f"{v2:.2f} m/s", delta_color="normal")
col3.metric("Vel. Balanza", f"{v3:.2f} m/s", delta=f"{v3-v2:.2f} m/s vs Sep")
col4.metric("Vel. Salida", f"{v4:.2f} m/s")

# Alertas
if v3 < v2:
    st.error("⚠️ ALERTA CRÍTICA: La Balanza es más LENTA que la separadora. ¡Habrá choques!")
else:
    st.success("✅ ESTADO ÓPTIMO: La Balanza es más rápida. Separación correcta garantizada.")

# ==========================================
# 🎬 GENERACIÓN DE LA GRÁFICA
# ==========================================

if st.button('▶️ Generar Simulación'):
    with st.spinner('Calculando física y generando animación... esto toma unos segundos.'):
        
        # Geometría
        alto_bolsa_m = 0.25
        limites = [L_entrada, 
                   L_entrada + L_separadora, 
                   L_entrada + L_separadora + L_balanza, 
                   L_entrada + L_separadora + L_balanza + L_salida]
        total_len = limites[3]

        # Configuración del Plot
        fig, ax = plt.subplots(figsize=(10, 3))
        ax.set_xlim(0, total_len)
        ax.set_ylim(0, 2)
        ax.set_aspect('equal')
        ax.set_xlabel("Metros")
        ax.set_yticks([])
        
        # Fondos
        colores_fondo = ['#e0e0e0', '#ccffcc', '#ccccff', '#fff2cc']
        nombres_zonas = ['Entrada', 'Separadora', 'BALANZA', 'Salida']
        prev_lim = 0
        for lim, col, nom in zip(limites, colores_fondo, nombres_zonas):
            ax.axvspan(prev_lim, lim, color=col, alpha=0.6)
            ax.text((prev_lim + lim)/2, 0.2, nom, ha='center', fontsize=8, color='#555')
            prev_lim = lim

        # Bolsas Iniciales
        pitch = largo_bolsa_m + distancia_entre_bolsas_m
        num_bolsas = int(total_len / pitch) + 2
        bolsas_data = [{'x': - (i * pitch), 'v': v1} for i in range(num_bolsas)]
        
        patches = []
        textos = []
        for b in bolsas_data:
            rect = plt.Rectangle((b['x'], 0.5), largo_bolsa_m, alto_bolsa_m, 
                                 facecolor='peru', edgecolor='black')
            txt = ax.text(b['x'], 0.6, texto_logo, ha='center', color='white', fontsize=6)
            ax.add_patch(rect)
            patches.append(rect)
            textos.append(txt)

        # Función de Update
        def update(frame):
            dt = 0.05
            for i, b in enumerate(bolsas_data):
                centro = b['x'] + largo_bolsa_m/2
                if centro < limites[0]: b['v'] = v1
                elif centro < limites[1]: b['v'] = v2
                elif centro < limites[2]: b['v'] = v3
                else: b['v'] = v4
                
                b['x'] += b['v'] * dt
                if b['x'] > total_len:
                    xs = [bd['x'] for bd in bolsas_data if bd is not b]
                    b['x'] = min(xs) - pitch if xs else -pitch

                patches[i].set_x(b['x'])
                textos[i].set_position((b['x'] + largo_bolsa_m/2, 0.5 + alto_bolsa_m/2))
                
                # Color error
                if limites[1] < centro < limites[2]:
                    if v3 < v2: patches[i].set_facecolor('red')
                    else: patches[i].set_facecolor('peru')
                else:
                    patches[i].set_facecolor('peru')
            return patches + textos

        ani = animation.FuncAnimation(fig, update, frames=200, interval=30, blit=False)
        
        # Renderizar en la Web
        components.html(ani.to_jshtml(), height=400)
        st.write("Nota: Si la animación va lenta, es por el navegador. Los cálculos son precisos.")

else:
    st.info("👈 Ajusta los valores en la barra lateral y presiona 'Generar Simulación'")