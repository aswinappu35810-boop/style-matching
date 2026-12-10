import logging
from urllib.parse import quote, quote_plus

from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from recommender.gemini import MatchError, analyze_image
from recommender.rag import build_outfits, retrieve

from .forms import MatchForm
from .models import Match

logger = logging.getLogger(__name__)


def shop_links(query):
    q = quote_plus(query)
    return {
        "Amazon": f"https://www.amazon.in/s?k={q}",
        "Flipkart": f"https://www.flipkart.com/search?q={q}",
        "Myntra": f"https://www.myntra.com/{quote(query.replace(' ', '-'), safe='')}",
        "Ajio": f"https://www.ajio.com/search/?text={q}",
        "Meesho": f"https://www.meesho.com/search?q={q}",
    }


@login_required
def photo_match(request):
    form = MatchForm(request.POST or None, request.FILES or None)
    error = None

    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            analysis = analyze_image(data["image"], data["occasion"])
            if not analysis.is_clothing:
                raise MatchError(
                    f"This is not a clothing image. It looks like {analysis.main_subject}. "
                    "Upload a clear photo of one clothing item, footwear or accessory."
                )
            candidates = retrieve(
                analysis, data["occasion"], data["size"], data["shoe_size"], data["budget"]
            )
            outfits = build_outfits(analysis, candidates, data["occasion"], data["budget"])
        except MatchError as exc:
            error = str(exc)
        except Exception as exc:
            # Network, quota and model errors from Gemini end up here.
            logger.exception("Matching failed")
            if "RESOURCE_EXHAUSTED" in str(exc):
                error = "The Gemini usage limit is used up. Try again later, or tomorrow."
            else:
                error = "The AI service failed. Wait a minute and try again."
        else:
            data["image"].seek(0)
            match = Match.objects.create(
                user=request.user,
                image=data["image"],
                occasion=data["occasion"],
                size=data["size"],
                shoe_size=data["shoe_size"],
                budget=data["budget"],
                analysis=analysis.model_dump(),
                outfits=outfits,
            )
            return redirect("results", match_id=match.id)

    return render(request, "wardrobe/match.html", {"form": form, "error": error, "nav": "match"})


@login_required
def results(request, match_id):
    match = get_object_or_404(Match, id=match_id, user=request.user)
    links = [
        {
            "phrase": f"{c['search_phrase']} under ₹{match.budget}",
            "shops": shop_links(
                f"{match.analysis['gender']} {c['search_phrase']} under {match.budget}"
            ),
        }
        for c in match.analysis["complements"]
    ]
    for outfit in match.outfits:
        outfit["left"] = match.budget - outfit["total"]
    return render(
        request, "wardrobe/results.html", {"match": match, "links": links, "nav": "match"}
    )
