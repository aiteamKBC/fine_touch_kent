from .test_api import CatalogFixture


class CatalogFilterTests(CatalogFixture):
    def results(self, **params):
        response = self.client.get("/api/products/", {"lang": "en", **params})
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_search_matches_collection_and_excludes_hidden_products(self):
        result = self.results(q="Filora")
        self.assertEqual({p["slug"] for p in result["results"]}, {self.pad.slug, self.box.slug})
        self.assertEqual(self.results(q="no matching piece")["count"], 0)

    def test_multiple_filters_intersect_and_do_not_duplicate_finishes(self):
        result = self.results(
            collection="filora,leyenda", finish="walnut-black,mahogany-black", type="desk-pads"
        )
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["results"][0]["slug"], self.pad.slug)
        self.assertEqual(self.results(finish="mahogany-black", collection="leyenda")["count"], 0)

    def test_personalization_and_ordering_work_with_pagination(self):
        self.pad.is_personalizable = True
        self.pad.save()
        result = self.results(personalizable="1", page_size=9)
        self.assertEqual([p["slug"] for p in result["results"]], [self.pad.slug])
        result = self.results(sort="name", page_size=2)
        self.assertEqual(len(result["results"]), 2)
        self.assertIsNotNone(result["next"])
        names = [p["name"] for p in self.results(sort="name")["results"]]
        self.assertEqual(names, sorted(names))
