# scripts/enrich_pkg/concept_content.py
"""AI-authored seed definitions for the concept-note stubs (Opus content).

Each value is the note BODY (markdown) that goes *below* the AI-generated
callout. Seed wikilinks point to other concept-vocabulary titles or existing
notes; links to not-yet-created concepts are intentional (they go live when the
note is added). Title keys must match concepts.readable_name() exactly.
"""

CONTENT = {
"White dwarf":
 "The compact, Earth-sized remnant left when a low- or intermediate-mass star "
 "(initial mass below ≈8 M☉) exhausts its nuclear fuel and sheds its envelope, "
 "supported against gravity by electron-degeneracy pressure. White dwarfs slowly "
 "cool over Gyr along well-defined [[Cooling models|cooling tracks]] and obey a "
 "[[Mass radius relation]] set by degeneracy. They are the endpoint of most "
 "[[Stellar evolution]].",

"Binary":
 "A gravitationally bound pair of stars orbiting a common centre of mass. Most "
 "stars form in binaries or higher-order [[Multiplicity|multiples]], and binary "
 "interaction through [[Mass transfer]] and [[Common envelope]] phases drives "
 "much of the [[Binary evolution]] that produces compact-object systems.",

"Spectroscopy":
 "Measurement of a source's flux as a function of wavelength. It yields "
 "[[Radial velocity|radial velocities]], [[Abundances]], effective temperatures "
 "and surface gravities, and is the backbone of [[White dwarf]] classification "
 "and [[Atmospheric models|atmospheric]] fitting.",

"Double degenerate":
 "A binary of two degenerate remnants, typically two [[White dwarf|white dwarfs]] "
 "(a [[Double white dwarf]]). Close systems are the leading [[Double white dwarf]] "
 "[[SN Ia progenitors|Type Ia supernova progenitor]] channel and prominent "
 "[[Gravitational waves|low-frequency GW]] sources.",

"Gaia":
 "ESA's astrometric space mission delivering parallaxes, proper motions and "
 "photometry for ~2 billion sources. It has revolutionised [[White dwarf]] "
 "censuses (the [[100 pc sample]]) and the discovery of [[Astrometry|astrometric]] "
 "binaries. See [[Gaia DR3]].",

"Photometry":
 "Measurement of source brightness through filters or over time. It underlies "
 "[[Light curves]], colour-based temperature estimates from [[Atmospheric models]], "
 "and the detection of [[Transits]] and [[Eclipsing binaries|eclipses]].",

"Common envelope":
 "A short-lived phase in which a binary's components orbit inside a shared "
 "envelope, ejecting it and dramatically shrinking the orbit. It is the principal "
 "route to close [[Double degenerate|double degenerates]] and "
 "[[Post-common-envelope binary|post-common-envelope binaries]], and a major "
 "uncertainty in [[Binary evolution]].",

"Atmospheric models":
 "Model atmospheres (LTE or [[NLTE]]) that predict the emergent spectrum and "
 "colours of a star as a function of effective temperature, surface gravity and "
 "composition. They are fit to [[White dwarf]] [[Spectroscopy|spectra]] and "
 "[[Photometry]] to derive stellar parameters.",

"Binary evolution":
 "The interacting evolution of close binaries through [[Mass transfer]], "
 "[[Common envelope]] phases and angular-momentum loss. It produces "
 "[[Cataclysmic variable|cataclysmic variables]], [[Double degenerate|double "
 "degenerates]] and candidate [[SN Ia progenitors]].",

"Pollution":
 "The presence of metals in a [[White dwarf]] atmosphere ([[DAZ white dwarf|DAZ]]/"
 "[[DZ white dwarf|DZ]] types), interpreted as ongoing [[Accretion]] of tidally "
 "disrupted [[Asteroids|planetary debris]]. It is a unique probe of exoplanetary "
 "[[Abundances|bulk compositions]]; the prototype variable is [[WD 1145+017]].",

"Exoplanets":
 "Planets orbiting stars other than the Sun, detected via [[Transits]], "
 "[[Radial velocity]] and [[Astrometry]]. Around [[White dwarf|white dwarfs]] "
 "their remnant debris appears as atmospheric [[Pollution]] and [[Debris]] discs.",

"Stellar evolution":
 "The life cycle of a star from the main sequence through the "
 "[[Asymptotic giant branch]] to a remnant — a [[White dwarf]], neutron star or "
 "[[Black hole]]. For low- and intermediate-mass stars it sets the "
 "[[Initial-final mass relation]] via [[Mass loss]].",

"Radial velocity":
 "The line-of-sight velocity measured from Doppler shifts of spectral lines. It "
 "is used to find and weigh binaries, including [[Double-lined binary|double-lined]] "
 "systems and the [[SPY survey]] [[Double degenerate|double degenerates]].",

"Light curves":
 "Brightness as a function of time, revealing [[Transits]], "
 "[[Eclipsing binaries|eclipses]], [[Pulsations]] and [[Rotation]]. They are the "
 "primary data product of [[K2 mission|K2]] and [[TESS]].",

"Debris":
 "Solid material — dust and larger bodies — orbiting a star. Around "
 "[[White dwarf|white dwarfs]] a [[Disintegrating planetesimals|disintegrating "
 "planetesimal]] feeds a [[Dust]] disc and atmospheric [[Pollution]].",

"Progenitors":
 "The precursor stars or systems of a given end state — e.g. the "
 "[[SN Ia progenitors|progenitors of Type Ia supernovae]], or the main-sequence "
 "progenitors that fix a [[White dwarf]] mass through the "
 "[[Initial-final mass relation]].",

"Mass transfer":
 "Flow of material from one binary component to its companion, via "
 "[[Roche-lobe overflow]] or stellar winds. It drives "
 "[[Cataclysmic variable|cataclysmic variables]], [[Accretion]] and the formation "
 "of [[Extremely low-mass white dwarf|low-mass white dwarfs]].",

"WD+MS binary":
 "A binary containing a [[White dwarf]] and a main-sequence star. It traces "
 "[[Post-common-envelope binary|post-common-envelope]] evolution and a likely "
 "[[SN Ia progenitors|Type Ia progenitor]] channel; some show [[Ba stars|barium]] "
 "enrichment from [[s-process]] [[Pollution]].",

"Transits":
 "Periodic dips in a [[Light curves|light curve]] as an orbiting body crosses the "
 "stellar disc. They detect [[Exoplanets]] and, around [[White dwarf|white "
 "dwarfs]], [[Disintegrating planetesimals|disintegrating debris]] ([[WD 1145+017]]).",

"Cooling models":
 "Theoretical tracks giving a [[White dwarf]] luminosity and temperature versus "
 "age — the basis of white-dwarf cosmochronology. They are sensitive to "
 "[[Crystallization]] and envelope [[Convection]].",

"Abundances":
 "Elemental compositions derived from [[Spectroscopy]]. In polluted "
 "[[White dwarf|white dwarfs]] the accreted-metal abundances reveal the bulk "
 "chemistry of disrupted [[Asteroids|planetary bodies]].",

"Accretion":
 "Capture of gas or solids onto a star or compact object. It powers "
 "[[Cataclysmic variable|cataclysmic variables]] and delivers the metals that "
 "produce [[White dwarf]] [[Pollution]].",

"Volume-limited sample":
 "A sample complete out to a fixed distance, such as the [[100 pc sample]]. It "
 "minimises selection bias for population statistics like the [[Mass distribution]] "
 "and [[Binary fraction]].",

"Mass distribution":
 "The distribution of stellar or remnant masses in a population. The "
 "[[White dwarf]] mass distribution peaks near 0.6 M☉ and encodes the "
 "[[Initial-final mass relation]] and [[Binary evolution]] history.",

"Merger rate":
 "The rate at which binaries coalesce. The [[Double white dwarf]] merger rate is "
 "central to [[SN Ia progenitors|Type Ia supernova]] rates and "
 "[[Gravitational waves|low-frequency GW]] predictions; it is constrained by the "
 "[[SPY survey]].",

"Astrometry":
 "Precise measurement of stellar positions and motions. [[Gaia]] astrometry "
 "yields parallaxes and reveals unseen companions through orbital wobble, "
 "parametrised by the [[AMRF]].",

"Initial-final mass relation":
 "The mapping between a star's initial main-sequence mass and its final "
 "[[White dwarf]] mass, set by [[Mass loss]] during [[Stellar evolution]]. It is "
 "calibrated with [[Open clusters|cluster]] white dwarfs and wide binaries.",

"Mass radius relation":
 "The relation between a [[White dwarf]] mass and radius fixed by electron "
 "degeneracy. It is tested directly with [[Eclipsing binaries|eclipsing]] systems "
 "and [[Gravitational redshift]] measurements.",

"Post-common-envelope binary":
 "A close binary hardened by surviving a [[Common envelope]] phase, often a "
 "[[WD+MS binary]]. These are progenitors of [[Cataclysmic variable|CVs]] and "
 "[[Double degenerate|double degenerates]].",

"Eclipsing binaries":
 "Binaries whose orbital plane is aligned so the components mutually eclipse, "
 "giving nearly model-independent masses and radii. Eclipsing "
 "[[Double white dwarf|double white dwarfs]] are prized tests of the "
 "[[Mass radius relation]].",

"Brown dwarf":
 "A substellar object below the hydrogen-burning limit (~0.075 M☉). They appear "
 "as a [[Substellar companion]] to [[White dwarf|white dwarfs]] and as survivors "
 "of [[Common envelope]] evolution.",

"Extremely low-mass white dwarf":
 "A helium-core [[White dwarf]] of mass ≲0.3 M☉ that can only form through binary "
 "[[Mass transfer]] within a Hubble time. ELMs are common among "
 "[[Double degenerate|double degenerates]] and predicted "
 "[[Gravitational waves|LISA]] sources.",

"Binary population synthesis":
 "Monte-Carlo modelling of binary populations through [[Binary evolution]] to "
 "predict birth rates and properties of [[Double degenerate|double degenerates]], "
 "[[Cataclysmic variable|CVs]] and [[SN Ia progenitors]].",

"Planets":
 "Bodies orbiting a star (see [[Exoplanets]]). Their survival and disruption "
 "during host [[Stellar evolution]] shape [[White dwarf]] [[Pollution]] and "
 "[[Planetary system]] dynamics.",

"Ultraviolet":
 "Short-wavelength radiation (~100–400 nm) where hot [[White dwarf|white dwarfs]] "
 "emit strongly. [[Hubble Space Telescope|HST]]/[[Cosmic Origins Spectrograph|COS]] "
 "UV spectra reveal photospheric metals and [[Circumstellar gas]].",

"Asymptotic giant branch":
 "The late phase of low- and intermediate-mass stars, with strong [[Mass loss]] "
 "and [[s-process]] nucleosynthesis, ending as a [[White dwarf]]. AGB winds pollute "
 "companions to form [[Ba stars]].",

"Magnetic fields":
 "Ordered fields (kG–GG) detected in a fraction of [[White dwarf|white dwarfs]] "
 "through Zeeman splitting and polarisation. They affect [[Accretion]], "
 "[[Spectral evolution]] and the visibility of [[Pulsations]].",

"SPY survey":
 "The ESO SN Ia Progenitor surveY — a large [[Radial velocity]] search for "
 "[[Double degenerate|double degenerates]] aimed at constraining the [[Merger rate]] "
 "and the [[SN Ia progenitors|Type Ia progenitor]] question.",

"Dust":
 "Small solid grains. Circumstellar dust discs around polluted "
 "[[White dwarf|white dwarfs]], detected in the [[Infrared]], trace tidally "
 "disrupted [[Asteroids]]; their [[Grain size]] constrains the disruption process.",

"Disintegrating planetesimals":
 "Small bodies being tidally fragmented and sublimated near a [[White dwarf]], "
 "producing transiting [[Dust]] clouds with cometary [[Light curves|light-curve]] "
 "shapes. The prototype is [[WD 1145+017]].",

"Binary fraction":
 "The fraction of stars in binary or higher-order systems — a key input to "
 "[[Binary population synthesis]] and [[Merger rate]] estimates, measured in "
 "[[Volume-limited sample|volume-limited samples]].",

"Pulsations":
 "Periodic stellar oscillations. Pulsating [[White dwarf|white dwarfs]] "
 "([[DAV]]/[[ZZ Ceti]] and DBV types) in the [[Instability strip]] enable "
 "[[Asteroseismology]].",

"Hubble Space Telescope":
 "NASA/ESA's optical–[[Ultraviolet|UV]] space telescope. Its "
 "[[Cosmic Origins Spectrograph|COS]] and STIS spectrographs are workhorses for "
 "[[White dwarf]] metal-[[Pollution]] studies.",

"Sloan Digital Sky Survey":
 "A wide-field imaging and [[Spectroscopy|spectroscopic]] survey that built the "
 "largest [[White dwarf]] catalogues and many [[WD+MS binary]] and "
 "[[Cataclysmic variable]] samples.",

"Variable stars":
 "Stars whose brightness changes with time — due to [[Pulsations]], "
 "[[Eclipsing binaries|eclipses]], [[Rotation]] or [[Accretion]] — surveyed in "
 "[[Light curves]] by [[K2 mission|K2]] and [[TESS]].",

"Double white dwarf":
 "A [[Double degenerate]] binary of two [[White dwarf|white dwarfs]]. Close "
 "systems merge within a Hubble time, feeding [[SN Ia progenitors|SN Ia]] and "
 "[[Gravitational waves|LISA]] populations; their [[Merger rate]] is set by the "
 "[[Separation distribution]].",

"Circumstellar gas":
 "Gas surrounding a star. Metallic gas discs and absorption around polluted "
 "[[White dwarf|white dwarfs]], seen in the [[Ultraviolet]] and in Ca II, trace "
 "ongoing [[Accretion]] of [[Debris]].",

"SN Ia progenitors":
 "The unsettled question of what explodes as a Type Ia supernova: the "
 "[[Single degenerate]] (WD plus a non-degenerate companion) versus the "
 "[[Double degenerate]] ([[Double white dwarf|WD+WD]] [[Merger rate|merger]]) "
 "channel. See [[Type Ia Supernovae]].",

"Tidal disruption":
 "Disruption of a body by tidal forces. Around [[White dwarf|white dwarfs]] it "
 "shreds [[Asteroids]] into [[Debris]] discs that cause atmospheric [[Pollution]].",

"Asteroids":
 "Rocky minor bodies. Their [[Tidal disruption]] around [[White dwarf|white "
 "dwarfs]] delivers the metals seen as [[Pollution]] and reveals exoplanetary "
 "[[Abundances]].",

"Substellar companion":
 "A [[Brown dwarf]] or planet bound to a star. Such companions are rare around "
 "[[White dwarf|white dwarfs]] and provide a stringent test of [[Common envelope]] "
 "survival.",

"Hertzsprung-Russell diagram":
 "The luminosity–temperature diagram on which stellar populations and "
 "evolutionary phases — main sequence, [[Asymptotic giant branch]], the "
 "[[White dwarf]] cooling track — are mapped. [[Gaia]] colour–magnitude diagrams "
 "are its modern form.",

"Subdwarf":
 "A hot, evolved, helium-burning star (sdB/sdO), usually stripped by binary "
 "[[Mass transfer]]. Subdwarfs are [[Compact objects|compact]] "
 "[[Double degenerate|double-degenerate]] and [[SN Ia progenitors]] candidates; "
 "see [[Hot subdwarf B]].",

"Kinematics":
 "Space motions of stars. [[Gaia]] velocities separate disc, thick-disc and "
 "[[Halo]] [[White dwarf]] populations and help constrain their ages.",

"Multiplicity":
 "The incidence of binary and higher-order ([[Triples]]) systems in a population. "
 "It sets the context for the [[Binary fraction]] and for [[Binary evolution]] "
 "outcomes.",

"X-rays":
 "High-energy photons. [[Accretion]] onto the white dwarf in "
 "[[Cataclysmic variable|CVs]] and coronal emission from companions make X-rays a "
 "useful probe of [[White dwarf]] binaries.",

"Ba stars":
 "Barium stars — G/K giants enriched in [[s-process]] elements by a former "
 "[[Asymptotic giant branch]] companion that is now a [[White dwarf]]. They are a "
 "[[WD+MS binary|WD+MS]] [[Pollution]] tracer.",

"Asteroseismology":
 "Inferring stellar interiors from [[Pulsations]]. For [[White dwarf|white "
 "dwarfs]] it probes [[Crystallization]], core composition and [[Rotation]].",

"DZ white dwarf":
 "A cool [[White dwarf]] whose spectrum shows only metal lines (no hydrogen or "
 "helium features), signalling heavy [[Pollution]] by accreted [[Debris]].",

"Rotation":
 "Spin of a star. [[White dwarf]] rotation periods — from [[Pulsations]], "
 "[[Photometry]] or line broadening — record angular-momentum evolution through "
 "[[Common envelope]] and [[Mass loss]].",

"DAZ white dwarf":
 "A hydrogen-atmosphere ([[DA]]) [[White dwarf]] that also shows metal lines — a "
 "polluted DA — evidencing ongoing [[Accretion]] of [[Asteroids|rocky debris]].",

"Black hole":
 "The [[Compact objects|compact remnant]] of the most massive stars, bounded by "
 "an event horizon. Stellar-mass black holes are high-frequency "
 "[[Gravitational waves]] sources, complementary to the [[Double white dwarf]] "
 "[[Milky Way|Galactic]] LISA sources.",

"Cataclysmic variable":
 "A close binary in which a [[White dwarf]] accretes from a companion via "
 "[[Roche-lobe overflow]]. CVs are the [[Accretion|accreting]] descendants of "
 "[[Post-common-envelope binary|post-common-envelope binaries]].",

"Infrared":
 "Long-wavelength radiation revealing cool [[Dust]] discs around polluted "
 "[[White dwarf|white dwarfs]] and [[Brown dwarf|brown-dwarf]] companions; probed "
 "by [[Spitzer]] and JWST.",

"Planetary system":
 "A star with orbiting [[Planets]], [[Asteroids]] and [[Debris]]. Remnants of such "
 "systems survive to the [[White dwarf]] stage, where their disruption produces "
 "[[Pollution]].",

"Instability strip":
 "The region of the [[Hertzsprung-Russell diagram]] where stars pulsate. The "
 "[[White dwarf]] [[DAV]]/[[ZZ Ceti]] strip enables [[Asteroseismology]].",

"Grain size":
 "The characteristic size of [[Dust]] grains in circumstellar discs, inferred "
 "from [[Transits]] and [[Infrared]] emission. It constrains the "
 "[[Tidal disruption]] of [[Asteroids]] and is well studied in [[WD 1145+017]].",

"Hot Jupiters":
 "Giant [[Exoplanets]] in very short-period orbits. Their survival or destruction "
 "during host [[Stellar evolution]] bears on the existence of "
 "[[Substellar companion|substellar companions]] to [[White dwarf|white dwarfs]].",

"Milky Way":
 "Our Galaxy. Its disc and [[Halo]] populations of [[White dwarf|white dwarfs]] "
 "and [[Double white dwarf|double white dwarfs]] dominate predicted "
 "[[Gravitational waves|LISA]] source counts and their [[Kinematics]].",

"Irradiated companion":
 "A close companion heated by a hot [[White dwarf]] or [[Subdwarf]] primary, "
 "producing a reflection-effect [[Light curves|light curve]] in "
 "[[Post-common-envelope binary|post-common-envelope binaries]].",

"Triples":
 "Hierarchical three-body systems. Kozai–Lidov cycles can drive an inner "
 "[[Double white dwarf]] to [[Merger rate|merge]], a proposed [[SN Ia progenitors]] "
 "channel; see [[Multiplicity]].",

"Open clusters":
 "Coeval, co-distant stellar groups whose [[White dwarf|white dwarfs]] calibrate "
 "the [[Initial-final mass relation]] and [[Cooling models|cooling ages]].",

"Separation distribution":
 "The distribution of binary orbital separations, shaped by [[Common envelope]] "
 "and [[Mass transfer]]. It is a key input to the [[Double white dwarf]] "
 "[[Merger rate]]; measured by the [[SPY survey]].",

"Double-lined binary":
 "A spectroscopic binary in which both components' lines are visible (SB2), "
 "yielding the mass ratio directly from [[Radial velocity|radial velocities]]. "
 "Such systems are especially valuable among [[Double white dwarf|double white "
 "dwarfs]].",

"100 pc sample":
 "The [[Volume-limited sample|volume-limited]] [[Gaia]] sample of objects within "
 "100 pc, nearly complete for [[White dwarf|white dwarfs]] and ideal for "
 "[[Mass distribution]] and [[Binary fraction]] statistics.",

"Crystallization":
 "The freezing of a cool [[White dwarf]] core into a Coulomb lattice, releasing "
 "latent heat that delays [[Cooling models|cooling]]. It is detectable as a "
 "[[Gaia]] colour–magnitude pile-up and through [[Asteroseismology]].",

"Spectral evolution":
 "Changes in a [[White dwarf]] spectral type ([[DA]]↔non-DA) as it cools, driven "
 "by [[Convection]], [[Accretion]] and [[Mass loss]] altering the visible "
 "atmosphere.",

"Eccentricity":
 "The non-circularity of an orbit. Binary eccentricities test [[Common envelope]] "
 "and tidal-circularisation theory and enter [[Astrometry|astrometric]] orbital "
 "([[AMRF]]) solutions.",

"Convection":
 "Energy transport by fluid motion in stellar and [[White dwarf]] envelopes. It "
 "sets [[Atmospheric models|atmospheric structure]], [[Spectral evolution]] and "
 "surface [[Abundances]].",

"Cosmic Origins Spectrograph":
 "The [[Ultraviolet|UV]] spectrograph on the [[Hubble Space Telescope]], widely "
 "used to detect photospheric metals and [[Circumstellar gas]] in "
 "[[White dwarf|white dwarfs]].",

"Mass loss":
 "Loss of stellar material by winds, strongest on the "
 "[[Asymptotic giant branch]]. It sets the [[Initial-final mass relation]] and "
 "enriches companions to form [[Ba stars]].",

"K2 mission":
 "The repurposed Kepler mission observing fields along the ecliptic, delivering "
 "precise [[Light curves]] for [[White dwarf]] [[Pulsations]], [[Transits]] and "
 "[[Variable stars]].",

"DQ white dwarf":
 "A [[White dwarf]] showing atmospheric carbon (e.g. C₂ Swan bands), produced by "
 "[[Convection|convective dredge-up]] of core carbon in cool helium-atmosphere "
 "stars.",

"Compact objects":
 "Degenerate or collapsed stellar remnants — [[White dwarf|white dwarfs]], neutron "
 "stars and [[Black hole|black holes]] — and the [[Gravitational waves]] sources "
 "they form.",

"TESS":
 "NASA's Transiting Exoplanet Survey Satellite, providing all-sky [[Light curves]] "
 "used for [[White dwarf]] [[Pulsations]], [[Eclipsing binaries]] and [[Transits]].",

"MCMC":
 "Markov-chain Monte-Carlo sampling — the standard method for Bayesian parameter "
 "estimation and uncertainties when fitting [[Light curves]], "
 "[[Radial velocity|RV curves]] and [[Atmospheric models|atmospheres]].",

# FRB / compact-object-channel concepts (added 2026-09-14, Claude Fable 5)
"Fast radio burst":
 "A millisecond-duration, highly dispersed extragalactic radio transient. Some "
 "repeat (e.g. FRB 121102); magnetars are the leading engine, and proposed "
 "formation channels include [[Double white dwarf]] mergers and "
 "[[Accretion-induced collapse]] — making the FRB rate a potential probe of "
 "[[Merger rate|WD-merger]]-born neutron stars. Dynamical formation in "
 "[[Globular cluster|globular clusters]] is invoked for sources in old stellar "
 "populations.",

"Accretion-induced collapse":
 "The collapse of an O-Ne [[White dwarf]] driven over the Chandrasekhar mass — by "
 "[[Accretion]] or a [[Double white dwarf]] merger — into a neutron star rather "
 "than a [[Type Ia Supernovae|SN Ia]] explosion. AIC offers a channel for forming "
 "millisecond pulsars and magnetars (and possibly [[Fast radio burst]] sources) "
 "without a core-collapse supernova, with weak natal kicks and low ejecta mass.",

"Globular cluster":
 "An old, dense, gravitationally bound star cluster. High stellar densities drive "
 "dynamical encounters that overproduce compact binaries — [[Cataclysmic "
 "variable|cataclysmic variables]], millisecond pulsars, [[Double white "
 "dwarf|double white dwarfs]] — relative to the field, making globular clusters "
 "laboratories for [[Binary evolution]] and dynamically induced "
 "[[Merger rate|mergers]].",

# added 2026-11-26, Claude Fable 5.2
"Millisecond pulsar":
 "A rotation-powered neutron star spinning with a period of a few to a few tens "
 "of milliseconds, with a weak magnetic field and a spin-down age of gigayears. "
 "In the standard picture it is an old neutron star recycled by [[Accretion]] "
 "from a companion in a low-mass X-ray binary, leaving a helium or CO "
 "[[White dwarf]] on a nearly circular orbit. Millisecond pulsars are "
 "overabundant in [[Globular cluster|globular clusters]]; "
 "[[Accretion-induced collapse]] is a proposed alternative birth channel.",

"Triple systems":
 "Hierarchical systems of three stars, where an outer tertiary orbits an inner "
 "binary. Secular effects (e.g. Kozai–Lidov eccentricity oscillations) can shrink "
 "the inner orbit, accelerating [[Common envelope]] evolution and "
 "[[Double white dwarf]] mergers. See the project note [[Triples]].",

"Delay-time distribution":
 "The distribution of times between a burst of [[Star formation]] and an event of "
 "interest — classically [[Type Ia Supernovae|SN Ia]] explosions or "
 "[[Double white dwarf]] mergers, where gravitational-wave inspiral yields the "
 "characteristic t⁻¹ form. The DTD connects observed event rates to progenitor "
 "channels and [[Merger rate|merger rates]].",
}
