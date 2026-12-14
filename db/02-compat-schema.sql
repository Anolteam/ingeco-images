-- Compatibility migration for ingeco-back@dev:
-- Chauffeurs may register before providing a VTC card number.
ALTER TABLE `CHAUFFEUR`
  MODIFY COLUMN `num_carte_vtc` VARCHAR(100) DEFAULT NULL;
