<!-- prompt_id: fix-v2 -->
Le test que tu as produit pour le parcours {{journey_id}} ({{title}}) n'est pas valide.

## Problème détecté ({{error_kind}})
```
{{error}}
```

## Ton code précédent
```python
{{code}}
```

## Rappel du parcours
Étapes :
{{steps}}
Résultats attendus :
{{expected}}

## Captures réelles de l'interface
{{context}}

Analyse la cause (sélecteur inexistant ? attente manquante ? texte inexact ? étape oubliée ?),
corrige UNIQUEMENT ce qui est nécessaire, en respectant toutes les règles initiales,
puis réponds avec le même format JSON strict (champ "assumptions" : explique la correction en une phrase).
