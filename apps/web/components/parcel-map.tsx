"use client";

import "maplibre-gl/dist/maplibre-gl.css";

import {
  Map as MapLibreMap,
  NavigationControl,
  ScaleControl,
  setWorkerUrl,
  type GeoJSONSource,
  type StyleSpecification,
} from "maplibre-gl";
import { useEffect, useRef, useState } from "react";

import type { Parcel } from "@/lib/api";

export type Focus = { lon: number; lat: number; zoom: number };

type Props = {
  parcel: Parcel | undefined;
  focus: Focus | undefined;
  onPick: (lon: number, lat: number) => void;
};

const STYLE_URL = "https://tiles.openfreemap.org/styles/positron";
const STYLE_TIMEOUT_MS = 6_000;
const POLAND: [number, number, number, number] = [14, 48.9, 24.5, 55];
/** Przy mniejszym zbliżeniu kliknięcie nie wskazuje jednej działki. */
const MIN_PICK_ZOOM = 14;

const EMPTY_STYLE: StyleSpecification = {
  version: 8,
  sources: {},
  layers: [{ id: "background", type: "background", paint: { "background-color": "#e9ece7" } }],
};

async function loadStyle(): Promise<StyleSpecification | undefined> {
  try {
    const response = await fetch(STYLE_URL, { signal: AbortSignal.timeout(STYLE_TIMEOUT_MS) });
    return response.ok ? ((await response.json()) as StyleSpecification) : undefined;
  } catch {
    return undefined;
  }
}

function showParcel(map: MapLibreMap, parcel: Parcel | undefined) {
  const source = map.getSource<GeoJSONSource>("parcel");
  if (!source) return;
  source.setData(
    parcel
      ? { type: "Feature", properties: {}, geometry: parcel.geometry }
      : { type: "FeatureCollection", features: [] },
  );
  if (parcel) map.fitBounds(parcel.bbox, { padding: 60, maxZoom: 19, duration: 0 });
}

export function ParcelMap({ parcel, focus, onPick }: Props) {
  const container = useRef<HTMLDivElement>(null);
  const [map, setMap] = useState<MapLibreMap>();
  const [problem, setProblem] = useState<"no_basemap" | "no_map">();
  const [zoomedIn, setZoomedIn] = useState(false);
  const pick = useRef(onPick);

  useEffect(() => {
    pick.current = onPick;
  }, [onPick]);

  useEffect(() => {
    let created: MapLibreMap | undefined;
    let cancelled = false;

    async function create() {
      const style = await loadStyle();
      if (cancelled || !container.current) return;
      if (!style) setProblem("no_basemap");
      try {
        setWorkerUrl("/maplibre/maplibre-gl-worker.mjs");
        created = new MapLibreMap({
          container: container.current,
          style: style ?? EMPTY_STYLE,
          bounds: POLAND,
          maxZoom: 20,
          dragRotate: false,
          pitchWithRotate: false,
          locale: {
            "NavigationControl.ZoomIn": "Przybliż",
            "NavigationControl.ZoomOut": "Oddal",
            "Map.Title": "Mapa działek",
          },
        });
      } catch (error) {
        console.error("Nie udało się uruchomić mapy", error);
        setProblem("no_map");
        return;
      }
      const instance = created;
      instance.touchZoomRotate.disableRotation();
      instance.addControl(new NavigationControl({ showCompass: false }), "top-right");
      instance.addControl(new ScaleControl({ unit: "metric" }), "bottom-left");
      instance.on("click", (event) => {
        if (instance.getZoom() >= MIN_PICK_ZOOM) pick.current(event.lngLat.lng, event.lngLat.lat);
        else instance.easeTo({ center: event.lngLat, zoom: instance.getZoom() + 3 });
      });
      instance.on("zoom", () => setZoomedIn(instance.getZoom() >= MIN_PICK_ZOOM));
      instance.once("load", () => {
        if (cancelled) return;
        instance.addSource("parcel", {
          type: "geojson",
          data: { type: "FeatureCollection", features: [] },
        });
        instance.addLayer({
          id: "parcel-fill",
          type: "fill",
          source: "parcel",
          paint: { "fill-color": "#0b3d91", "fill-opacity": 0.12 },
        });
        instance.addLayer({
          id: "parcel-halo",
          type: "line",
          source: "parcel",
          paint: { "line-color": "#ffffff", "line-width": 7 },
        });
        instance.addLayer({
          id: "parcel-line",
          type: "line",
          source: "parcel",
          paint: { "line-color": "#0b3d91", "line-width": 3 },
        });
        setMap(instance);
      });
    }

    void create();
    return () => {
      cancelled = true;
      created?.remove();
      setMap(undefined);
    };
  }, []);

  useEffect(() => {
    if (map) showParcel(map, parcel);
  }, [map, parcel]);

  useEffect(() => {
    if (map && focus) map.jumpTo({ center: [focus.lon, focus.lat], zoom: focus.zoom });
  }, [map, focus]);

  if (problem === "no_map") {
    return (
      <p className="p-6">
        Ta przeglądarka nie może wyświetlić mapy. Znajdź działkę po adresie lub numerze.
      </p>
    );
  }

  return (
    <div className="relative h-full" data-map-ready={map ? "true" : "false"}>
      <div ref={container} className="h-full" />
      {map && zoomedIn && (
        <>
          <span
            aria-hidden
            className="pointer-events-none absolute top-1/2 left-1/2 -translate-1/2 text-2xl leading-none text-foreground"
          >
            +
          </span>
          <button
            type="button"
            className="button-secondary absolute top-3 left-3 whitespace-nowrap shadow-md"
            onClick={() => {
              const { lng, lat } = map.getCenter();
              onPick(lng, lat);
            }}
          >
            Sprawdź działkę w środku mapy
          </button>
        </>
      )}
      {map && !zoomedIn && (
        <p className="pointer-events-none absolute top-3 left-3 rounded-md bg-surface px-3 py-2 text-sm shadow-md">
          Przybliż mapę, aby wskazać działkę
        </p>
      )}
      {problem === "no_basemap" && (
        <p className="absolute right-3 bottom-28 left-3 rounded-md bg-surface px-3 py-2 text-sm shadow-md">
          Podkład mapy jest teraz niedostępny. Granice działki nadal się wyświetlą.
        </p>
      )}
    </div>
  );
}
