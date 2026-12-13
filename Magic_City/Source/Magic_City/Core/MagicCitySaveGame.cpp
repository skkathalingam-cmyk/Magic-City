#include "Core/MagicCitySaveGame.h"

UMagicCitySaveGame::UMagicCitySaveGame()
	: SaveSlotName(TEXT("MagicCity_Slot0"))
	, UserIndex(0)
	, CurrentChapter(1)
	, ActiveProtagonist(FName(TEXT("Marcus")))
	, MarcusSuspicionLevel(0)
	, ValHeatLevel(0)
	, SavedLocation(FVector::ZeroVector)
	, SavedRotation(FRotator::ZeroRotator)
{
}
