"""Produit une galerie locale et un rapport d'inspection, sans éditer les PNG."""

from __future__ import annotations

import argparse
import csv
import json
import os
from collections import Counter
from pathlib import Path

import cv2

import config
from collect_data import check_image
from dataset_provenance import capture_metadata, image_provenance, load_provenance


def visual_flags(image) -> list[str]:
    """Repère des défauts possibles qui demandent une décision humaine."""
    if image is None:
        return []
    count, _, stats, _ = cv2.connectedComponentsWithStats(image)
    fragments = sum(stats[index, cv2.CC_STAT_AREA] >= 8
                    for index in range(1, count))
    contours, hierarchy = cv2.findContours(
        image, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE
    )
    holes = 0
    if hierarchy is not None:
        holes = sum(
            hierarchy[0][index][3] != -1 and cv2.contourArea(contour) >= 8
            for index, contour in enumerate(contours)
        )
    flags = []
    if fragments > 1:
        flags.append("fragments blancs")
    if holes:
        flags.append("trous à vérifier")
    return flags


def collect_rows(root: Path, gallery: Path) -> list[dict[str, str]]:
    """Inventorie les captures et les anomalies avec les chemins réels."""
    provenance = load_provenance(root)
    rows = []
    for participant in (*config.PARTICIPANTS_TRAIN, config.PARTICIPANT_TEST):
        for gesture in config.GESTURES:
            folder = root / participant / gesture
            for path in sorted(folder.glob("*")):
                if not path.is_file():
                    continue
                origin, session = image_provenance(path, root, provenance)
                if origin == "synthetic":
                    continue
                image, quality = check_image(path)
                flags = visual_flags(image)
                if origin == "mismatch":
                    flags.insert(0, "geste du nom différent du dossier")
                    session = capture_metadata(path.name).get("session", "")
                if quality != "valide":
                    flags.insert(0, quality)
                rows.append({
                    "participant": participant,
                    "geste": gesture,
                    "session": session or "inconnue",
                    "fichier": path.name,
                    "chemin": path.relative_to(root).as_posix(),
                    "image": os.path.relpath(
                        path.resolve(), gallery.parent.resolve()
                    ).replace(os.sep, "/"),
                    "origine": origin,
                    "statut_fichier": quality,
                    "alertes": ", ".join(flags),
                })
    return rows


def write_gallery(rows: list[dict[str, str]], output: Path) -> None:
    """Écrit une galerie autonome avec filtres et décisions locales."""
    data = json.dumps(rows, ensure_ascii=False).replace("<", "\\u003c")
    document = """<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport"
content="width=device-width,initial-scale=1"><title>Inspection des silhouettes</title>
<style>
:root{font-family:system-ui,sans-serif;color:#e8ebf2;background:#111722}
body{max-width:1500px;margin:auto;padding:24px}h1{font-size:1.65rem}
.note{color:#b7c1d1;max-width:85ch}.tools{display:flex;flex-wrap:wrap;gap:10px;
align-items:end;margin:22px 0}label{display:grid;gap:5px;font-size:.88rem}
select,input,button{background:#263346;color:#fff;border:1px solid #63748b;
border-radius:6px;padding:8px}button{cursor:pointer}button:hover{background:#354b66}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(195px,1fr));gap:14px}
.card{background:#1c2635;border:1px solid #3b4d63;border-radius:9px;
padding:11px}.card img{width:100%;aspect-ratio:1;object-fit:contain;
image-rendering:pixelated;background:#000}.name{font-size:.77rem;overflow-wrap:anywhere;
min-height:2.5em}.meta,.flag{font-size:.8rem;margin:6px 0}.flag{color:#ffca7c}
.choice{display:flex;gap:6px;flex-wrap:wrap}.choice button{font-size:.76rem}
.choice button.active{background:#17765c;border-color:#59d5a0}
.pager{display:flex;align-items:center;gap:10px;margin:20px 0}
</style></head><body><h1>Inspection des silhouettes</h1>
<p class="note">Les alertes automatiques servent à choisir les images à examiner.
Vérifiez vous-même les mains tronquées, la segmentation et la lisibilité du geste.
Vos décisions restent dans ce navigateur et peuvent être exportées en CSV.
Les fichiers PNG du dataset ne sont pas modifiés.</p>
<div class="tools">
<label>Participant<select id="participant"></select></label>
<label>Geste<select id="geste"></select></label>
<label>Session<select id="session"></select></label>
<label>Affichage<select id="mode"><option value="all">Toutes</option>
<option value="flags">Avec alerte</option><option value="mismatch">Geste incohérent</option>
<option value="review">À revoir / recollecter</option></select></label>
<label>Rechercher un nom<input id="search" type="search"></label>
<button id="export">Exporter mes décisions CSV</button></div>
<p id="summary"></p><div id="grid" class="grid"></div>
<div class="pager"><button id="previous">Précédent</button>
<span id="page"></span><button id="next">Suivant</button></div>
<script>
const rows=DATA_PLACEHOLDER;
const perPage=60;
const filters=['participant','geste','session','mode','search'];
const choices={};
try{Object.assign(choices,JSON.parse(localStorage.getItem('gesture-inspection-v1')||'{}'));}
catch(error){}
let page=0;
function element(id){return document.getElementById(id)}
function options(id,values,initial){
  const select=element(id);select.innerHTML='';
  for(const value of values){const option=document.createElement('option');
    option.value=value;option.textContent=value==='all'?'Tous':value;
    select.appendChild(option)}select.value=initial;
}
options('participant',['all',...new Set(rows.map(row=>row.participant))],'all');
options('geste',['all',...new Set(rows.map(row=>row.geste))],'all');
options('session',['session2','session1','inconnue','all'],'session2');
function key(row){return row.chemin}
function filtered(){return rows.filter(row=>
  (element('participant').value==='all'||row.participant===element('participant').value)&&
  (element('geste').value==='all'||row.geste===element('geste').value)&&
  (element('session').value==='all'||row.session===element('session').value)&&
  row.fichier.toLowerCase().includes(element('search').value.toLowerCase())&&
  (element('mode').value==='all'||
   (element('mode').value==='flags'&&row.alertes)||
   (element('mode').value==='mismatch'&&row.origine==='mismatch')||
   (element('mode').value==='review'&&['revoir','recollecter'].includes(choices[key(row)]))));}
function render(){
  const visible=filtered();page=Math.min(page,Math.max(0,Math.ceil(visible.length/perPage)-1));
  element('summary').textContent=visible.length+' image(s) affichables sur '+rows.length+
    ' · '+visible.filter(row=>row.alertes).length+' avec alerte';
  element('page').textContent='Page '+(page+1)+' / '+Math.max(1,Math.ceil(visible.length/perPage));
  const grid=element('grid');grid.replaceChildren();
  for(const row of visible.slice(page*perPage,(page+1)*perPage)){
    const card=document.createElement('article');card.className='card';
    const image=document.createElement('img');image.src=row.image;
    image.alt=row.fichier;image.loading='lazy';card.appendChild(image);
    const name=document.createElement('p');name.className='name';name.textContent=row.fichier;
    card.appendChild(name);
    const meta=document.createElement('p');meta.className='meta';
    meta.textContent=[row.participant,row.geste,row.session].join(' · ');card.appendChild(meta);
    if(row.alertes){const flag=document.createElement('p');flag.className='flag';
      flag.textContent=row.alertes;card.appendChild(flag)}
    const bar=document.createElement('div');bar.className='choice';
    for(const value of ['conserver','revoir','recollecter']){
      const button=document.createElement('button');button.textContent=value;
      button.className=choices[key(row)]===value?'active':'';
      button.onclick=()=>{choices[key(row)]=value;
        try{localStorage.setItem('gesture-inspection-v1',JSON.stringify(choices))}
        catch(error){}render()};bar.appendChild(button)}
    card.appendChild(bar);grid.appendChild(card);
  }
}
for(const id of filters)element(id).addEventListener('input',()=>{page=0;render()});
element('previous').onclick=()=>{page=Math.max(0,page-1);render()};
element('next').onclick=()=>{page++;render()};
element('export').onclick=()=>{
  const header=['participant','geste','session','fichier','chemin','alertes','decision'];
  const escape=value=>'"'+String(value??'').replaceAll('"','""')+'"';
  const lines=[header.join(','),...rows.map(row=>
    [...header.slice(0,-1).map(field=>row[field]),choices[key(row)]||''].map(escape).join(','))];
  const blob=new Blob(['\\ufeff'+lines.join('\\r\\n')],{type:'text/csv;charset=utf-8'});
  const link=document.createElement('a');link.href=URL.createObjectURL(blob);
  link.download='decisions_inspection.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
render();
</script></body></html>"""
    output.write_text(document.replace("DATA_PLACEHOLDER", data), encoding="utf-8")


def main() -> None:
    """Génère la galerie et le rapport des images à examiner."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=config.DATASET_DIR)
    parser.add_argument("--output", type=Path,
                        default=config.RESULTS_DIR / "inspection_gallery.html")
    args = parser.parse_args()
    rows = collect_rows(args.dataset, args.output)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_gallery(rows, args.output)
    report = args.output.with_name("inspection_a_verifier.csv")
    with report.open("w", encoding="utf-8-sig", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=(
            "participant", "geste", "session", "fichier", "chemin",
            "origine", "statut_fichier", "alertes",
        ))
        writer.writeheader()
        writer.writerows({key: row[key] for key in writer.fieldnames}
                         for row in rows if row["alertes"])
    summary = Counter(row["session"] for row in rows)
    print(f"Galerie : {args.output} ({len(rows)} images)")
    print(f"Sessions : {dict(summary)}")
    print(f"Images signalées : {sum(bool(row['alertes']) for row in rows)}")
    print(f"Rapport : {report}")


if __name__ == "__main__":
    main()
