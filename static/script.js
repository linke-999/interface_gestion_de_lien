const monTexte = "salut";
console.log(monTexte);


const le_statut = document.getElementById("statut");
const nb_attente = document.getElementById("nb-attente");
const console_affichage = document.getElementById("liste-file");
const entre_user = document.getElementById("champ-lien");
const formulair = document.getElementById("formulaire");
const consolespy = document.getElementById("console"); 

async function chargerEtat() {
    const reponse = await fetch("/etat");
    const donnees = await reponse.json();
    console.log(donnees);
    
    le_statut.textContent = donnees.statut;

    if (donnees.file.length != 0){
        console_affichage.innerHTML = "";
        nb_attente.textContent = donnees.file.length;

        for (const element of donnees.file) {
            console_affichage.innerHTML += `<li>${element}</li>`;
        }
    }else{
        
        console_affichage.innerHTML = `<li>Aucun lien en attente</li>`;
        nb_attente.textContent = donnees.file.length;
        

    }

    consolespy.textContent = donnees.logs.join("\n");
    consolespy.scrollTop = consolespy.scrollHeight;
    
}
async function ajoutlien(event) {
    event.preventDefault();
    const entre_user_envoie = entre_user.value
    const reponse = await fetch("/ajouter", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lien: entre_user_envoie })
        
    });
    entre_user.value = "";
    chargerEtat()
}

chargerEtat()
setInterval(chargerEtat, 2000);
formulair.addEventListener("submit", ajoutlien);