
const AREA_DATA = {
  clima:{title:'Clima espacial',desc:'Ejemplo de texto aquí. Completar con una explicación breve de la línea, su alcance y el tipo de contenidos que se mostrarán.',meta:'Ejemplo: proyectos, publicaciones y noticias vinculadas a clima espacial.'},
  muografia:{title:'Muografía',desc:'Ejemplo de texto aquí. Completar con una explicación breve de la línea, su alcance y el tipo de contenidos que se mostrarán.',meta:'Ejemplo: casos de uso, equipo, artículos y resultados por definir.'},
  humedad:{title:'Humedad del suelo',desc:'Ejemplo de texto aquí. Completar con una explicación breve de la línea, su alcance y el tipo de contenidos que se mostrarán.',meta:'Ejemplo: instrumentación, estimación, métodos y materiales.'},
  instrumentacion:{title:'Instrumentación y tecnologías de detección',desc:'Ejemplo de texto aquí. Completar con una explicación breve de la línea, su alcance y el tipo de contenidos que se mostrarán.',meta:'Ejemplo: detectores, adquisición, electrónica y desarrollo experimental.'},
  simulacion:{title:'Entornos de simulación de alto rendimiento',desc:'Ejemplo de texto aquí. Completar con una explicación breve de la línea, su alcance y el tipo de contenidos que se mostrarán.',meta:'Ejemplo: simulación, modelado, software y análisis de datos.'}
};
function activateArea(root, key){
  root.querySelectorAll('.node[data-area]').forEach(n=>n.classList.toggle('active', n.dataset.area===key));
  const title=root.querySelector('[data-info-title]');
  const desc=root.querySelector('[data-info-desc]');
  const meta=root.querySelector('[data-info-meta]');
  if(title) title.textContent = AREA_DATA[key].title;
  if(desc) desc.textContent = AREA_DATA[key].desc;
  if(meta) meta.textContent = AREA_DATA[key].meta;
}
window.addEventListener('DOMContentLoaded',()=>{
  document.querySelectorAll('[data-orbit-root]').forEach(root=>{
    root.querySelectorAll('.node[data-area]').forEach(n=>n.addEventListener('click',()=>activateArea(root,n.dataset.area)));
    activateArea(root,'clima');
  });
});
