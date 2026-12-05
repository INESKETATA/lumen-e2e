# Journal de prompts

Chaque appel au modèle : étape, parcours, version du prompt, tokens, latence, réponse.

## 1. generate — J01 (tentative 0)

- Prompt : `gen-grounded-v3` · Modèle : `openai/gpt-oss-120b` · Cache : non
- Tokens : 3422 entrée / 943 sortie · Latence : 3.07 s · Coût estimé : 0.02441 $

<details><summary>Prompt utilisateur</summary>

```markdown
## Parcours à automatiser
- Identifiant : J01
- Titre : Connexion réussie
- Priorité : critique

Étapes :
1. Ouvrir la page de connexion
2. Saisir l'e-mail et le mot de passe valides d'Alice
3. Valider le formulaire

Résultats attendus (chacun doit être vérifié) :
- L'utilisateur est redirigé vers le catalogue
- Le nom « Alice Ben Salah » est affiché dans l'en-tête

## Comptes de test
valid:
  email: alice@novashop.test
  password: Password123!
  name: Alice Ben Salah
locked:
  email: locked@novashop.test
  password: Password123!

## Captures réelles de l'interface (application NovaShop)
### Écran `login` — /login — état : visiteur non connecté
Arbre d'accessibilité (ARIA) :
```yaml
- banner:
  - link "NovaShop":
    - /url: /products
  - navigation "Navigation principale":
    - link "Produits":
      - /url: /products
    - link "Panier (0)":
      - /url: /cart
    - link "Se connecter":
      - /url: /login
- main:
  - heading "Se connecter" [level=1]
  - text: E-mail
  - textbox "E-mail"
  - text: Mot de passe
  - textbox "Mot de passe"
  - button "Se connecter"
  - paragraph: "Compte de démonstration : alice@novashop.test / Password123!"
- contentinfo: NovaShop — application de démonstration (v1)
```
Attributs utilisables :
```
<a data-testid="nav-cart"> texte="Panier (0)"
<input id="email" name="email" type="email"> label="E-mail"
<input id="password" name="password" type="password"> label="Mot de passe"
<button data-testid="login-submit" type="submit"> texte="Se connecter"
```

### Écran `products` — /products — état : catalogue juste après connexion d'Alice (chargement asynchrone terminé)
Arbre d'accessibilité (ARIA) :
```yaml
- banner:
  - link "NovaShop":
    - /url: /products
  - navigation "Navigation principale":
    - link "Produits":
      - /url: /products
    - link "Panier (0)":
      - /url: /cart
    - link "Mes commandes":
      - /url: /orders
    - text: Alice Ben Salah
    - button "Se déconnecter"
- main:
  - status: Bienvenue, Alice Ben Salah !
  - heading "Nos produits" [level=1]
  - search:
    - text: Recherche
    - textbox "Recherche":
      - /placeholder: Rechercher un produit
    - text: Catégorie
    - combobox "Catégorie":
      - option "Toutes" [selected]
      - option "Audio"
      - option "Informatique"
      - option "Maison"
    - text: Trier par
    - combobox "Trier par":
      - option "Par défaut" [selected]
      - option "Prix croissant"
      - option "Prix décroissant"
      - option "Nom"
    - button "Rechercher"
  - paragraph: 12 produits
  - article:
    - text: Informatique
    - heading "Ordinateur portable Aero 14" [level=3]:
      - link "Ordinateur portable Aero 14":
        - /url: /product/1
    - paragraph: 2 899,00 TND
    - button "Ajouter au panier"
  - article:
    - text: Informatique
    - heading "Clavier mécanique K2" [level=3]:
      - link "Clavier mécanique K2":
        - /url: /product/2
    - paragraph: 249,00 TND
    - button "Ajouter au panier"
  - article:
    - text: Informatique
    - heading "Souris ergonomique M5" [level=3]:
      - link "Souris ergonomique M5":
        - /url: /product/3
    - paragraph: 119,00 TND
    - button "Ajouter au panier"
  - article:
    - text: Informatique
    - heading "Écran 27 pouces QHD" [level=3]:
      - link "Écran 27 pouces QHD":
        - /url: /product/4
    - paragraph: 1 150,00 TND
    - button "Ajouter au panier"
  - article:
    - text: Audio
    - heading "Casque audio Studio X" [level=3]:
      - link "Casque audio Studio X":
        - /url: /product/5
    - paragraph: 459,00 TND
    - button "Ajouter au panier"
  - article:
    - text: Audio
    - heading "Écouteurs sans fil Buds" [level=3]:
      - link "Écouteurs sans fil Buds":
        - /url: /product/6
    - paragraph: 189,00 TND
    - button "Ajouter au panier"
  - article:
    - text: Audio
    - heading "Enceinte portable Wave" [level=3]:
      - link "Enceinte portable Wave":
        - /url: /product/7
    - paragraph: 299,00 TND
    - button "Ajouter au panier"
  - article:
    - text: Audio
    - heading "Microphone USB Podcast" [level=3]:
      - link "Microphone USB Podcast":
        - /url: /product/8
    - paragraph: 349,00 TND
    - button "Ajouter au panier"
  - article:
    - text: Maison
    - heading "Lampe de bureau LED" [level=3]:
      - link "Lampe de bureau LED":
        - /url: /product/9
    - paragraph: 89,00 TND
    - button "Ajouter au panier"
  - article:
    - text: Maison
    - heading "Cafetière filtre Aroma" [level=3]:
      - link "Cafetière filtre Aroma":
        - /url: /product/10
    - paragraph: 159,00 TND
    - button "Ajouter au panier"
  - article:
    - text: Maison
    - heading "Bouilloire inox" [level=3]:
      - link "Bouilloire inox":
        - /url: /product/11
    - paragraph: 79,00 TND
    - button "Ajouter au panier"
  - article:
    - text: Maison
    - heading "Diffuseur d'arômes" [level=3]:
      - link "Diffuseur d'arômes":
        - /url: /product/12
    - paragraph: 65,00 TND
    - button "Ajouter au panier"
- contentinfo: NovaShop — application de démonstration (v1)
```
Attributs utilisables :
```
<a data-testid="nav-cart"> texte="Panier (0)"
<span data-testid="current-user"> texte="Alice Ben Salah"
<button type="submit"> texte="Se déconnecter"
<input id="search" name="q" type="text" placeholder="Rechercher un produit"> label="Recherche"
<select id="category" name="category"> label="Catégorie"
<select id="sort" name="sort"> label="Trier par"
<button type="submit"> texte="Rechercher"
<p data-testid="result-count"> texte="12 produits"
<article data-testid="product-card"> texte="INFORMATIQUE Ordinateur portable Aero 14 2 899,00 TND Ajoute"
<p data-testid="product-price"> texte="2 899,00 TND"
<button data-testid="add-to-cart-1"> texte="Ajouter au panier"
<article data-testid="product-card"> texte="INFORMATIQUE Clavier mécanique K2 249,00 TND Ajouter au pani"
<p data-testid="product-price"> texte="249,00 TND"
<button data-testid="add-to-cart-2"> texte="Ajouter au panier"
<article data-testid="product-card"> texte="INFORMATIQUE Souris ergonomique M5 119,00 TND Ajouter au pan"
<p data-testid="product-price"> texte="119,00 TND"
<button data-testid="add-to-cart-3"> texte="Ajouter au panier"
<article data-testid="product-card"> texte="INFORMATIQUE Écran 27 pouces QHD 1 150,00 TND Ajouter au pan"
<p data-testid="product-price"> texte="1 150,00 TND"
<button data-testid="add-to-cart-4"> texte="Ajouter au panier"
<article data-testid="product-card"> texte="AUDIO Casque audio Studio X 459,00 TND Ajouter au panier"
<p data-testid="product-price"> texte="459,00 TND"
<button data-testid="add-to-cart-5"> texte="Ajouter au panier"
<article data-testid="product-card"> texte="AUDIO Écouteurs sans fil Buds 189,00 TND Ajouter au panier"
<p data-testid="product-price"> texte="189,00 TND"
<button data-testid="add-to-cart-6"> texte="Ajouter au panier"
<article data-testid="product-card"> texte="AUDIO Enceinte portable Wave 299,00 TND Ajouter au panier"
<p data-testid="product-price"> texte="299,00 TND"
<button data-testid="add-to-cart-7"> texte="Ajouter au panier"
<article data-testid="product-card"> texte="AUDIO Microphone USB Podcast 349,00 TND Ajouter au panier"
<p data-testid="product-price"> texte="349,00 TND"
<button data-testid="add-to-cart-8"> texte="Ajouter au panier"
<article data-testid="product-card"> texte="MAISON Lampe de bureau LED 89,00 TND Ajouter au panier"
<p data-testid="product-price"> texte="89,00 TND"
<button data-testid="add-to-cart-9"> texte="Ajouter au panier"
<article data-testid="product-card"> texte="MAISON Cafetière filtre Aroma 159,00 TND Ajouter au panier"
<p data-testid="product-price"> texte="159,00 TND"
<button data-testid="add-to-cart-10"> texte="Ajouter au panier"
<article data-testid="product-card"> texte="MAISON Bouilloire inox 79,00 TND Ajouter au panier"
<p data-testid="product-price"> texte="79,00 TND"
<button data-testid="add-to-cart-11"> texte="Ajouter au panier"
<article data-testid="product-card"> texte="MAISON Diffuseur d'arômes 65,00 TND Ajouter au panier"
<p data-testid="product-price"> texte="65,00 TND"
<button data-testid="add-to-cart-12"> texte="Ajouter au panier"
```

Produis maintenant le JSON demandé pour le parcours J01.

```
</details>

<details><summary>Réponse</summary>

```json
{
  "journey_id": "J01",
  "test_name": "test_successful_login_redirects_to_catalog",
  "code": "import re\nfrom playwright.sync_api import Page, expect\n\n\ndef test_successful_login_redirects_to_catalog(page: Page) -> None:\n    \"\"\"J01 — Connexion réussie.\"\"\"\n    # Étape : ouvrir la page de connexion\n    page.goto(\"/login\")\n    # Étape : saisir l'e‑mail valide\n    page.get_by_label(\"E-mail\").fill(\"alice@novashop.test\")\n    # Étape : saisir le mot de passe valide\n    page.get_by_label(\"Mot de passe\").fill(\"Password123!\")\n    # Étape : valider le formulaire\n    page.get_by_test_id(\"login-submit\").click()\n    # Vérification : redirection vers le catalogue\n    expect(page).to_have_url(re.compile(r\"/products$\"))\n    # Vérification : le nom de l'utilisateur apparaît dans l'en‑tête\n    expect(page.get_by_test_id(\"current-user\")).to_have_text(\"Alice Ben Salah\")\n",
  "selectors": [
    "get_by_label('E-mail')",
    "get_by_label('Mot de passe')",
    "get_by_test_id('login-submit')",
    "get_by_test_id('current-user')"
  ],
  "assumptions": [
    "Le bouton de connexion déclenche une redirection immédiate vers /products après un login valide."
  ]
}
```
</details>
