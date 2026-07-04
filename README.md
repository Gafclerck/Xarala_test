# Xarala — Test technique Full-Stack

Dossier : `NomPrenom_Xarala_Test_FullStack`

Ce dépôt couvre :

- **Partie A** (obligatoire) : webhook de paiement fiable
- **Partie B2** (scénario choisi) : API d'inscription anti-doublons

Chaque partie est indépendante (app Django séparée), avec son propre code, ses propres tests, et sa propre section ci-dessous.

---

## Sommaire

- [Partie A — Webhook de paiement fiable](#partie-a--webhook-de-paiement-fiable)
- [Partie B2 — API d'inscription anti-doublons](#partie-b2--api-dinscription-anti-doublons)
- [Usage de l'IA (global)](#usage-de-lia-global)

---

## Partie A — Webhook de paiement fiable

### Installation

```bash
pip install django djangorestframework
python manage.py migrate
python manage.py runserver
```

Endpoint : `POST /webhooks/payment`

Body attendu :

```json
{
  "transaction_id": "tx-001",
  "order_id": 1,
  "status": "success",
  "amount": "1000.00",
  "timestamp": 1234567890,
  "signature": "<hmac_sha256>"
}
```

### Choix techniques

**Vérification de signature**
HMAC-SHA256 avec clé partagée. Le serveur reconstruit le payload reçu (`request.data`) sans le champ `signature`, le sérialise en JSON avec `sort_keys=True` (garantit un ordre de clés identique entre client et serveur), puis compare la signature calculée à celle reçue via `hmac.compare_digest` (comparaison en temps constant, résistante aux attaques par timing).

Limite assumée : la signature est vérifiée sur `request.data` (après parsing JSON), pas sur les octets bruts de la requête (`request.body`). Plus simple à mettre en œuvre en 3h, mais moins strict que l'approche de référence utilisée par des agrégateurs comme Stripe, qui signent le corps brut avant tout parsing via un header dédié (`Wave-Signature` ou `Orange-Signature`). C'est ce que je ferai s'il y avait plus de temps.

**Idempotence (rejeu du même webhook)**
Contrainte `unique=True` sur `PaymentEvent.transaction_id` en base. Si le même `transaction_id` est rejoué, la tentative de création lève une `IntegrityError`, catchée pour renvoyer un `200 OK` (`"already processed"`) plutôt qu'une erreur toujours 200 pour que e pas creer de boucle infini de requettes etant donne que l'agregateru renvois si different de 2xx.

**Cohérence montant**
Si le montant reçu diffère du montant de la commande (`Order.amount`), on ne marque **jamais** la commande payée. On trace l'anomalie en créant quand même un `PaymentEvent` avec `status="anomaly"`, pour garder une preuve consultable manuellement, plutôt que de silencieusement ignorer l'événement.

**Réponses HTTP**
Toujours `200 OK` sur un webhook traité avec succès (y compris rejeu ou anomalie documentée) pour éviter que l'agrégateur ne le retente inutilement. `400 Bad Request` réservé aux cas réellement invalides (signature invalide, commande introuvable, champs manquants), cas où un retry de l'agrégateur avec les mêmes données ne changerait rien tant que le problème sous-jacent n'est pas corrigé .

### Tests

```bash
python manage.py test payment
```

Couverture : rejeu du même webhook (idempotence), montant incohérent (anomalie tracée, commande non marquée payée), signature invalide (rejet en 400).

---

## Partie B2 — API d'inscription anti-doublons

### Installation

```bash
pip install django djangorestframework requests
python manage.py migrate
python manage.py runserver
```

Endpoint : `POST /registrations`

Body attendu :

```json
{
  "name": "Amadou Abdoul-Gafar",
  "email": "amadou@gmail.com",
  "phone_whatsapp": "+221771234567",
  "city": "Dakar"
}
```

### Choix techniques

**Validation du téléphone**
Format international générique via `RegexValidator` : `^\+[1-9]\d{7,14}$`. Accepte n'importe quel indicatif pays valid,

**Anti-doublon (email OU téléphone)**
Double protection :

1. Vérification applicative avant insertion (`Inscrit.objects.filter(Q(email__iexact=...) | Q(phone_whatsapp=...))`) → réponse HTTP 200 propre avec `already_registered: true` si trouvé.
2. Contrainte `unique=True` en base sur `email` et `phone_whatsapp`, avec `IntegrityError` catché → filet de sécurité si deux requêtes concurrentes passent la première vérification en même temps (race condition en pic de trafic). Sans ce niveau 2, un pic de requêtes simultanées identiques pourrait créer plusieurs doublons.

**Rate limiting**
`AnonRateThrottle` de DRF, scope dédié (`register`), limité par IP anonyme. Simple et suffisant pour filtrer un flood basique sans bloquer les vrais visiteurs.

**Anti-bot**
Honeypot : champ `website` ajouté au serializer, à cacher en CSS côté formulaire front. Un humain ne le voit ni ne le remplit ; un bot qui remplit tous les champs se fait piéger , rejet en 400. Choisi plutôt qu'un captcha pour ne pas ajouter de friction à l'inscription (public grand public, mobile, 3G).

**Webhook sortant**
Envoi asynchrone (thread daemon) vers un système d'automatisation mocké (webhook.site), pour ne pas bloquer la réponse HTTP pendant le pic de trafic. Retry avec backoff exponentiel (1s, 2s, 4s), 3 tentatives max, puis abandon loggé.

### Tests

```bash
python manage.py test inscription
```

Couverture : doublon (email/téléphone), téléphone invalide (hors format international), pic de requêtes concurrentes (20 requêtes simultanées, une seule inscription créée grâce à la contrainte DB).

---

## Usage de l'IA (global)

Développé avec l'assistance de Claude (Anthropic) sur les deux parties :

- **Partie A** : tests écrits en majeure partie avec l'IA, puis relus, testés et corrigés manuellement (voir commentaire en tête de `payment/tests.py`). Claude a aussi aidé à diagnostiquer un bug bloquant avant rendu concernant la logique de vérification de signature, qui comparait des données non correspondantes entre client et serveur.

- **Partie B2** : revue et correction du code initial , conception de la stratégie anti-doublon à deux niveaux (applicatif + contrainte DB), rédaction des tests. Certains choix techniques viennent directement de suggestions de l'IA que je ne connaissais pas au préalable - notamment l'utilisation d'un champ caché (honeypot) pour filtrer les bots et l'utilisation de `throttle_classes` de DRF pour le rate limiting. J'ai analysé chaque proposition avant de la retenir, en vérifiant qu'elle était pertinente, réalisable et adaptée au contexte du projet.

Je précise également que je découvrais Django avec ce test. J'ai passé une bonne partie de la journée de vendredi à lire la documentation officielle pour comprendre la syntaxe et les mécanismes de base du framework. Je travaille deja avec fastApi donc c'etait assez rapide, les deux frameworks partageant des concepts proches (routing, validation via schémas/serializers, vues asynchrones). L'IA m'a aidé à accélérer cet apprentissage, en veillant à comprendre chaque solution proposée avant de l'intégrer.
