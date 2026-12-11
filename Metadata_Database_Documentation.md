# Metadata Database Documentation

The data in this database is extracted from three places:

- `DataSeriesList.xlsx` cleaned into `cleaned_Run76.xlsx` and `run68_with_trigger.xlsx`
- `nsdf-dark-matter-cli` library
- the UMN wiki

## Contents

- [Schema](#schema)
- [Where the data came from](#where-the-data-came-from)
- [Assumptions](#assumptions)
- [Limitations](#limitations)
- [Planned additions and improvements](#planned-additions-and-improvements)
- [Where the trigger wiring scheme comes from](#where-the-trigger-wiring-scheme-comes-from)

---

## Schema

```mermaid
erDiagram
    SOURCE_CONFIG ||--o{ METADATA : explains_primary_source
    SOURCE_CONFIG }o..o{ METADATA : explains_secondary_source
    SHIELD_CONFIG ||--o{ METADATA : explains_shield
    TRIGGER_CONFIG ||--o{ METADATA : explains_trigger
    RUN_CONTEXT ||--o{ METADATA : has_context

    SOURCE_CONFIG {
        int source_config_id PK
        text source
        numeric x
        numeric y
        text description
        jsonb configuration
    }

    SHIELD_CONFIG {
        int shield_config_id PK
        jsonb configuration
        text description
    }

    TRIGGER_CONFIG {
        int trigger_config_id PK
        jsonb configuration
        text description
        jsonb wiring_scheme
    }

    RUN_CONTEXT {
        int run_number PK
        text run_summary
        text[] image_links
    }

    METADATA {
        text series PK
        int run_number FK
        int primary_source_config_id FK
        int[] secondary_source_config_id "array of source_config ids, checked by trigger"
        int shield_config_id FK
        int trigger_config_id FK
        int duration_min
        int number_of_files
        text trigger
        text bias "text, e.g. +50 or -197.3"
        text notes
        timestamp timestamp
        int num_physics_triggers
        int num_random_triggers
        int num_unknown_triggers
        text run_diary
        text setup
    }
```

`METADATA` is the central table. Each row is one data series, and the four config tables and `RUN_CONTEXT` describe the setup around it.

### `METADATA`

| Column                       | Type      | Key | Notes                                            |
| ---------------------------- | --------- | --- | ------------------------------------------------ |
| `series`                     | text      | PK  |                                                  |
| `run_number`                 | int       | FK  | References `RUN_CONTEXT`                         |
| `primary_source_config_id`   | int       | FK  | References `SOURCE_CONFIG`                       |
| `secondary_source_config_id` | int[]     |     | Array of `source_config` IDs, checked by trigger |
| `shield_config_id`           | int       | FK  | References `SHIELD_CONFIG`                       |
| `trigger_config_id`          | int       | FK  | References `TRIGGER_CONFIG`                      |
| `duration_min`               | int       |     |                                                  |
| `number_of_files`            | int       |     |                                                  |
| `trigger`                    | text      |     |                                                  |
| `bias`                       | text      |     | Stored as text, e.g. `+50` or `-197.3`           |
| `notes`                      | text      |     |                                                  |
| `timestamp`                  | timestamp |     |                                                  |
| `num_physics_triggers`       | int       |     |                                                  |
| `num_random_triggers`        | int       |     |                                                  |
| `num_unknown_triggers`       | int       |     |                                                  |
| `run_diary`                  | text      |     |                                                  |
| `setup`                      | text      |     | Empty for now                                    |

### `SOURCE_CONFIG`

| Column             | Type    | Key | Notes |
| ------------------ | ------- | --- | ----- |
| `source_config_id` | int     | PK  |       |
| `source`           | text    |     |       |
| `x`                | numeric |     |       |
| `y`                | numeric |     |       |
| `description`      | text    |     |       |
| `configuration`    | jsonb   |     |       |

### `SHIELD_CONFIG`

| Column             | Type  | Key | Notes |
| ------------------ | ----- | --- | ----- |
| `shield_config_id` | int   | PK  |       |
| `configuration`    | jsonb |     |       |
| `description`      | text  |     |       |

### `TRIGGER_CONFIG`

| Column              | Type  | Key | Notes |
| ------------------- | ----- | --- | ----- |
| `trigger_config_id` | int   | PK  |       |
| `configuration`     | jsonb |     |       |
| `description`       | text  |     |       |
| `wiring_scheme`     | jsonb |     |       |

### `RUN_CONTEXT`

| Column        | Type   | Key | Notes |
| ------------- | ------ | --- | ----- |
| `run_number`  | int    | PK  |       |
| `run_summary` | text   |     |       |
| `image_links` | text[] |     |       |

### Relationships

| From             | To         | Relationship                                                                          |
| ---------------- | ---------- | ------------------------------------------------------------------------------------- |
| `SOURCE_CONFIG`  | `METADATA` | `explains_primary_source`: one config, many series                                    |
| `SOURCE_CONFIG`  | `METADATA` | `explains_secondary_source`: many-to-many, via the `secondary_source_config_id` array |
| `SHIELD_CONFIG`  | `METADATA` | `explains_shield`                                                                     |
| `TRIGGER_CONFIG` | `METADATA` | `explains_trigger`                                                                    |
| `RUN_CONTEXT`    | `METADATA` | `has_context`                                                                         |

---

## Where the data came from

> **Note:** Also look at `note.txt` in each table's creation folder for more details.

"Written" in the tables below means the value was written by hand from my own understanding. It can be changed if needed.

### `METADATA`

| Column                       | Populated from                                                                                                                                         |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `series`                     | A combination of the series from `cleaned_Run76.xlsx` and `run68_with_trigger.xlsx`, because `uploaded_files.txt` doesn't have the full list of series |
| `run_number`                 | `cleaned_Run76.xlsx` and `run68_with_trigger.xlsx`                                                                                                     |
| `primary_source_config_id`   | `cleaned_Run76.xlsx` and `run68_with_trigger.xlsx`                                                                                                     |
| `secondary_source_config_id` | Every experiment has a second source that cannot be removed: Am-241 (6). Any others come from `cleaned_Run76.xlsx` and `run68_with_trigger.xlsx`       |
| `shield_config_id`           | Leave it blank or join schema                                                                                                                          |
| `trigger_config_id`          | `cleaned_Run76.xlsx` and `run68_with_trigger.xlsx`                                                                                                     |
| `duration_min`               | `cleaned_Run76.xlsx` and `run68_with_trigger.xlsx`                                                                                                     |
| `number_of_files`            | Count of the prefixes (series) extracted from `uploaded_files.txt`                                                                                     |
| `trigger`                    | `cleaned_Run76.xlsx` and `run68_with_trigger.xlsx`                                                                                                     |
| `bias`                       | `cleaned_Run76.xlsx` and `run68_with_trigger.xlsx`                                                                                                     |
| `notes`                      | `cleaned_Run76.xlsx` and `run68_with_trigger.xlsx` (`notes` and `notes2` combined)                                                                     |
| `timestamp`                  | `cleaned_Run76.xlsx` and `run68_with_trigger.xlsx`                                                                                                     |
| `num_physics_triggers`       | `nsdf-dark-matter-cli` (see the trigger counts note below)                                                                                             |
| `num_random_triggers`        | `nsdf-dark-matter-cli` (see the trigger counts note below)                                                                                             |
| `num_unknown_triggers`       | `nsdf-dark-matter-cli` (see the trigger counts note below)                                                                                             |
| `run_diary`                  | The wiki, extracted with a RAG-based system (not included in this repo)                                                                                |
| `setup`                      | The wiki, extracted with a RAG-based system (not included in this repo)                                                                                |

**Trigger counts:** `num_physics_triggers`, `num_random_triggers` and `num_unknown_triggers` are extracted from the `nsdf-dark-matter-cli` library. `download.py` and `cli.py` are tweaked to download only the trigger count CSV instead of all three files. These changes are not included in this repo because they are not official changes to the library.

### `SOURCE_CONFIG`

| Column             | Populated from                                                             |
| ------------------ | -------------------------------------------------------------------------- |
| `source_config_id` |                                                                            |
| `source`           | `cleaned_Run76.xlsx` and `run68_with_trigger.xlsx`                         |
| `x`                | `cleaned_Run76.xlsx`. Run 68 doesn't have a 2D source mover, so it is NULL |
| `y`                | `cleaned_Run76.xlsx`. Run 68 doesn't have a 2D source mover, so it is NULL |
| `description`      | Written                                                                    |
| `configuration`    | The wiki                                                                   |

#### `configuration`

Example (`source_config_id = 1`):

```json
{
  "type": "PuBe",
  "activation": {
    "strength": 1.96e6,
    "strength_units": "nC/s",
    "date_ISO8601": "2013-04-13T00:00:00.000"
  },
  "inside_cryostat_bool": false,
  "isotopes": ["238Pu", "239Pu", "240Pu", "241Pu", "242Pu", "241Am"],
  "geometry": {
    "shape": "cylinder",
    "height_inch": 0.635,
    "diameter_inch": 0.82
  },
  "image_links": ["url1", "url2"]
}
```

Where each field came from:

| Field                       | Populated from                                                          |
| --------------------------- | ----------------------------------------------------------------------- |
| `type`                      | The wiki                                                                |
| `activation.strength`       | The wiki                                                                |
| `activation.strength_units` | The wiki                                                                |
| `activation.date_ISO8601`   | The wiki                                                                |
| `inside_cryostat_bool`      | The wiki                                                                |
| `isotopes`                  | The wiki                                                                |
| `geometry.shape`            | The wiki (only PuBe has a proper geometry, the other sources have none) |
| `geometry.height_inch`      | The wiki                                                                |
| `geometry.diameter_inch`    | The wiki                                                                |
| `image_links`               | Needs to be added                                                       |

### `SHIELD_CONFIG`

| Column             | Populated from |
| ------------------ | -------------- |
| `shield_config_id` |                |
| `configuration`    | The wiki       |
| `description`      | The wiki       |

#### `configuration`

Example (`shield_config_id = 1`):

```json
{
  "shielding_bool": true,
  "structure": [
    {
      "type": "HDPE",
      "purpose": "neutron blocking",
      "description": "Neutron-blocking shield made of high-density polyethylene (HDPE). HDPE is used due to its high hydrogen content (CH2-CH2), which allows neutrons to lose energy through interactions with protons. The shield is built from 1-inch thick slabs stacked to achieve approximately 20 cm thickness. No shielding is present above the dewar. Instead, the walls are extended to reduce the solid angle for neutron entry.",
      "placement": "around the dewar",
      "image_links": ["url1", "url2"]
    },
    {
      "type": "Lead",
      "purpose": "gamma rays blocking",
      "description": "Lead shield constructed as a multi-layer assembly installed within a frame. The shield consists of 5 layers of lead sandwiched between 3 aluminum layers.",
      "placement": "surrounding the polyethylene shield",
      "image_links": ["url1", "url2"]
    },
    {
      "type": "Boron",
      "purpose": "neutron blocking",
      "description": "Boron socks made from nylon ripstop fabric constructed as cylindrical tubes. The primary socks are about 100 inches in length and divided into segmented sections of 11.5 inches with approximately 1 inch gaps between sections, with a 4.5 inch section designed to sit on top of the detectors. The socks are sewn with 1/2 inch seams after fabric gluing and filled section by section. Additional socks are made for bottom detectors, including five socks of 20 inches length and two socks of 27 inches length, which are not segmented and are filled continuously.",
      "placement": "covering the detectors",
      "image_links": ["url1", "url2"]
    }
  ]
}
```

Where each field came from:

| Field                     | Populated from                                     |
| ------------------------- | -------------------------------------------------- |
| `shielding_bool`          | `cleaned_Run76.xlsx` and `run68_with_trigger.xlsx` |
| `structure[].type`        | `cleaned_Run76.xlsx` and `run68_with_trigger.xlsx` |
| `structure[].purpose`     | The wiki                                           |
| `structure[].description` | The wiki                                           |
| `structure[].placement`   | The wiki                                           |
| `structure[].image_links` | Needs to be added                                  |

### `TRIGGER_CONFIG`

| Column              | Populated from                                               |
| ------------------- | ------------------------------------------------------------ |
| `trigger_config_id` |                                                              |
| `configuration`     | The wiki, `cleaned_Run76.xlsx` and `run68_with_trigger.xlsx` |
| `description`       | Written                                                      |
| `wiring_scheme`     | The wiki, written                                            |

#### `configuration`

Example (`trigger_config_id = 1`):

```json
{
  "detectors": [
    {
      "type": "NaI",
      "channel": ["DCRCX(4)"],
      "low_trigger_level": null,
      "high_trigger_level": null
    },
    { "type": "SiHV", "channel": ["DCRC50(3)", "DCRC55(1)"] }
  ]
}
```

Where each field came from:

| Field                            | Populated from                                     |
| -------------------------------- | -------------------------------------------------- |
| `detectors[].type`               | `cleaned_Run76.xlsx` and `run68_with_trigger.xlsx` |
| `detectors[].channel`            | The wiki                                           |
| `detectors[].low_trigger_level`  | Needs to be added                                  |
| `detectors[].high_trigger_level` | Needs to be added                                  |

#### `wiring_scheme`

Example (`trigger_config_id = 1`):

```json
{
  "device": "S104",
  "readout_side": "side 2",
  "connections": [
    { "detector": "Side1pD", "dib": "DIB1", "dib_slot": "A", "channel": null },
    { "detector": "Side1pB", "dib": "DIB1", "dib_slot": "B", "channel": null },
    {
      "detector": "Side2pE",
      "dib": "DIB1",
      "dib_slot": "C",
      "channel": "DCRC55(1) pD"
    },
    {
      "detector": "Side2pD",
      "dib": "DIB1",
      "dib_slot": "D",
      "channel": "DCRC50(3) pD"
    },
    { "detector": "Side1pE", "dib": "DIB1", "dib_slot": "Q", "channel": null },
    { "detector": "Side1pF", "dib": "DIB3", "dib_slot": "A", "channel": null },
    {
      "detector": "Side2pF",
      "dib": "DIB3",
      "dib_slot": "B",
      "channel": "DCRC55(1) pB"
    },
    {
      "detector": "Side2pC",
      "dib": "DIB3",
      "dib_slot": "C",
      "channel": "DCRC55(1) pA"
    },
    {
      "detector": "Side2pB",
      "dib": "DIB3",
      "dib_slot": "D",
      "channel": "DCRC50(3) pA"
    },
    { "detector": "Side1pC", "dib": "DIB3", "dib_slot": "Q", "channel": null },
    { "detector": "Side1pA", "dib": "DIB4", "dib_slot": "C", "channel": null },
    {
      "detector": "Side2pA",
      "dib": "DIB4",
      "dib_slot": "D",
      "channel": "DCRC50(3) pB"
    }
  ]
}
```

Where each field came from: all fields come from the wiki.

> **Note:** For a more detailed explanation of how the trigger wiring scheme was put together, see [Where the trigger wiring scheme comes from](#where-the-trigger-wiring-scheme-comes-from).

### `RUN_CONTEXT`

| Column        | Populated from                   |
| ------------- | -------------------------------- |
| `run_number`  |                                  |
| `run_summary` | Empty for now, needs to be added |
| `image_links` | Empty for now, needs to be added |

---

> **Note:** Run 68 uses the S101 trigger and Run 76 uses the S104 trigger.

## Assumptions

- Once NaI trigger high and low values are added, the trigger window stays the same for all following series until new values are set.
- In the trigger wiring scheme, the DIB to detector wiring never changes.
- Run 68 has some experiments with no lead (Pb). We assume the polyethylene shielding (HDPE) is still in place for those.

## Limitations

- Some series are in the database but cannot be downloaded using the CLI.
- Many run diaries are empty in Run 68.
- Some Run 68 series have NULL values for sources.
- We are not adding IbIs when they are mentioned in `run68_with_trigger.xlsx` (Run 68).
- Always check `run_diary` and `setup` when looking at `trigger_config`, because it only describes the base configuration for the run. The trigger config changes in some series.

## Planned additions and improvements

- Add the fields marked "needs to be added", e.g. image links and trigger window.
- `bias` is text and should be changed to numeric. It is text for now because some values look like `50-60-50`.
- `trigger_config` table, `trigger_config_id` 3 (NaI detectors only): the wiring scheme needs to be updated. It should look like the image below. It only comes from Run 68, because Run 76 has no NaI-only series.

  ![NaI wiring scheme: Detector B connects to DCRC4pB and Detector C connects to DCRC4pA](images/NaI_wiring_scheme.png)

- Add the NaI trigger high and low values from `NaI_trigger_values.csv` (make the necessary fixes to the CSV first) in `tables creation/trigger_config`. Also check the `note.txt` there.
- Change the `wiring_scheme` JSON to include only the important information, like the tables below.

**Run 68, Side 1 readout**

| DIB channel | Sensor  | DCRC         |
| ----------- | ------- | ------------ |
| DIB1 A      | SIDE1pE | DCRC55(1) pA |
| DIB1 B      | SIDE1pB | DCRC55(1) pB |
| DIB1 C      | SIDE1pD | DCRC55(1) pC |
| DIB3 C      | SIDE1pA | DCRC50(3) pB |
| DIB4 C      | SIDE1pC | DCRC50(3) pC |
| DIB4 D      | SIDE1pF | DCRC50(3) pD |

**Run 76, Side 2 readout (base)**

| DIB channel | Sensor  | DCRC         |
| ----------- | ------- | ------------ |
| DIB3 C      | Side2pC | DCRC55(1) pA |
| DIB3 B      | Side2pF | DCRC55(1) pB |
| DIB1 C      | Side2pE | DCRC55(1) pD |
| DIB3 D      | Side2pB | DCRC50(3) pA |
| DIB4 D      | Side2pA | DCRC50(3) pB |
| DIB1 D      | Side2pD | DCRC50(3) pD |

## Where the trigger wiring scheme comes from

The connection goes detector → DIB → DCRC channel.

> **Note:** HV 1 and HV 2 go to different DCRCs in the two runs. In Run 68, HV 1 goes to DCRC55(1). In Run 76, HV 1 goes to DCRC50(3).

### Run 68 base wiring scheme

**In short:** Run 68 reads out side 1 (device `S101`). Each detector is wired to a DIB channel. The signal then goes through filters, cables and HV connectors to HV 1 or HV 2, which end at DCRC55(1) and DCRC50(3) respectively. Triggering is on the DCRC3 channels (Side1 pA, pC, pF).

```text
DIB1/3/4 → 3.2 MHz filters 2/3/1 → cable 3/1/2 → gender changer 3/?/2 → HVConn 1/3/2 → HV 1/2 → DCRC55(1)/DCRC50(3)
```

The images below show the base Run 68 wiring scheme, e.g. HV1 pA → DCRC55(1) pA.

![Run 68 map of DIB channel, detector channel and DCRC channel (HV side 2, readout side 1)](images/run68_connection.png)
![Run 68 signal path from the DIBs to the DCRC channels](images/run68_setup.png)

### Run 76 base wiring scheme

**In short:** Run 76 reads out side 2 (device `S104`). Each detector is wired to a DIB channel. The signal then goes through cables and a diverter to the side 2 HV connectors, then to HV 1 (L) or HV 2 (R), which end at DCRC50(3) and DCRC55(1) respectively. DCRC33(2) is for HV control, and the NaI trigger signal goes to DCRCX(4).

```text
Cables 2/3/1 → diverter/nothing/nothing → Side2-readout HV CONN 1/3/2 → HV 1(L)/2(R) → DCRC50(3)/DCRC55(1)
DCRC33(2) → HV control
NaI trigger signal → DCRCX(4)
```

The images below show the base Run 76 wiring scheme.

![Run 76 channel map from tower and cable to DCRC and HV output](images/run76_HV_connection.png)
![S104 detector electrical checkout, DIB channel to detector channel](images/run76_DIB_connection.png)
![Run 76 signal path from the cables to the DCRC channels](images/run76_setup.png)
