---
title: Sobre el proyecto
---

# Sobre el proyecto

<p class="lead">Projeto Congresso reúne, en un solo lugar y en lenguaje simple, cómo vota cada diputado y senador de Brasil y cuánto indicó cada uno en enmiendas al Presupuesto federal. Los datos son oficiales y públicos; lo que hacemos es organizarlos, cruzarlos y explicarlos.</p>

## La idea

Las enmiendas parlamentarias mueven decenas de miles de millones de reales por año y llegan a casi todos los municipios del país. Al mismo tiempo, el gobierno necesita votos en el Congreso para aprobar lo que propone. La pregunta que mueve el proyecto es de ciencia política: **¿los pagos de enmiendas van de la mano con los votos a favor del gobierno?**

Para responder, el proyecto reúne todas las votaciones nominales de la Cámara de Diputados y del Senado desde 2019, la orientación del gobierno en cada una y todos los pagos de enmiendas registrados en el Portal de la Transparencia. El método está descrito en [Cómo funciona](./metodologia) y cualquier persona puede revisar el código.

El resultado es siempre una **asociación estadística**. Ayuda a entender el funcionamiento del sistema político, pero no es prueba de intercambio de votos ni acusación contra nadie. Votar con el gobierno, o en su contra, e indicar enmiendas son actividades legítimas del mandato.

## Principios

<div class="cartoes">
  <div class="cartao"><h3>Datos oficiales</h3><p>Cámara de Diputados, Senado Federal y Portal de la Transparencia (CGU). Nada se escribe a mano; todo se descarga y se actualiza automáticamente todos los días.</p></div>
  <div class="cartao"><h3>Código abierto</h3><p>Cada paso, de la recolección al cálculo, está en <a href="https://github.com/gustavoaguiar-cmd/projeto-congresso">GitHub</a>. Los datos tratados se pueden descargar libremente en <a href="https://huggingface.co/datasets/gustavoaguiar-cmd/projeto-congresso-dados">Hugging Face</a>.</p></div>
  <div class="cartao"><h3>Lenguaje neutral</h3><p>Mostramos lo que dicen los números y lo que no dicen. Los mismos criterios valen para todos los partidos y todos los gobiernos.</p></div>
  <div class="cartao"><h3>Gratuito y sin anuncios</h3><p>Cualquier persona puede usarlo, citarlo y reutilizarlo, incluso en investigación, periodismo y en el aula.</p></div>
</div>

## Cómo ayudar

El proyecto lo mantiene una persona, en su tiempo libre, y se sostiene con ayuda voluntaria. Hay varias formas de contribuir:

- **Ideas y correcciones.** ¿Vio un dato equivocado, un nombre cambiado o una explicación confusa? Abra un [issue en GitHub](https://github.com/gustavoaguiar-cmd/projeto-congresso/issues) o escriba al contacto de abajo. Los pedidos de corrección siguen el mismo camino público para todos.
- **Código y análisis.** Quien programa o estudia datos puede proponer mejoras directamente en el repositorio.
- **Difusión.** Comparta una página que le haya ayudado a entender algo.
- **Donación.** Ayuda a pagar el dominio y los servicios y a mantener el proyecto actualizado.

<a id="doacoes"></a>

## Donaciones

<div class="explica">
<p><b>Donaciones voluntarias, sin ninguna influencia sobre lo que se publica.</b> Donar no da derecho a acceso anticipado, a pedir análisis ni a cambiar o retirar datos.</p>
<p><b>No aceptamos donaciones</b> de gobiernos y organismos públicos (Unión, estados, municipios, cámaras, consorcios y empresas públicas), de parlamentarios en ejercicio (federales, estatales y municipales) y sus gabinetes, ni de partidos políticos. Una donación de estas fuentes identificada después se devuelve.</p>
<p><b>Cuentas abiertas.</b> Todo lo que entra y sale queda registrado en el archivo <a href="https://github.com/gustavoaguiar-cmd/projeto-congresso/blob/main/FINANCAS.md">FINANCAS.md</a>, actualizado todos los meses.</p>
</div>

```js
const pixCodigo = "00020126530014BR.GOV.BCB.PIX0131contato@projetocongresso.com.br5204000053039865802BR5925Gustavo de Antonio Aguiar6009SAO PAULO621405109zcqyVVnrG6304A056";
const botaoCopiar = html`<button class="botao cheio" type="button">Copiar código Pix</button>`;
botaoCopiar.onclick = async () => {
  try { await navigator.clipboard.writeText(pixCodigo); botaoCopiar.textContent = "¡Código copiado!"; }
  catch { botaoCopiar.textContent = "Seleccione el código de abajo y cópielo"; }
};
```

<div class="pix">
  <div class="pix-qr"><img src="./pix-qr.svg" alt="Código QR del Pix para donaciones al Projeto Congresso" width="220" height="220"></div>
  <div class="pix-texto">
    <h3>Done por Pix</h3>
    <p><b>Clave (e-mail):</b> contato@projetocongresso.com.br<br><b>Titular:</b> Gustavo de Antonio Aguiar, mantenedor del proyecto</p>
    <p>Pix es el sistema de pagos instantáneos de Brasil: apunte la cámara de la app de su banco al código QR o use el "Pix copia e cola". El valor es libre. Para donar desde el exterior, escríbanos.</p>
    ${botaoCopiar}
    <details><summary>Ver el código "copia e cola"</summary><code class="pix-codigo">${pixCodigo}</code></details>
  </div>
</div>

## Contacto

<p>Dudas, sugerencias, correcciones o colaboraciones de investigación: <a href="mailto:contato@projetocongresso.com.br">contato@projetocongresso.com.br</a>.</p>

<p class="muted">Proyecto independiente, sin vínculo con partidos, gobiernos ni con el Congreso Nacional. Hecho por Gustavo.</p>
