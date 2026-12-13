#include "Core/MagicCityGameInstance.h"
#include "Core/MagicCitySaveGame.h"
#include "Kismet/GameplayStatics.h"

UMagicCityGameInstance::UMagicCityGameInstance()
{
}

void UMagicCityGameInstance::Init()
{
	Super::Init();
	UE_LOG(LogTemp, Log, TEXT("MagicCityGameInstance initialized. ActiveProtagonist=%s, Chapter=%d"),
		*ActiveProtagonist.ToString(), CurrentChapter);
}

void UMagicCityGameInstance::SetStoryFlag(FName FlagName, bool bValue)
{
	StoryFlags.Add(FlagName, bValue);
}

bool UMagicCityGameInstance::GetStoryFlag(FName FlagName) const
{
	if (const bool* Found = StoryFlags.Find(FlagName))
	{
		return *Found;
	}
	return false;
}

void UMagicCityGameInstance::SetActiveProtagonist(FName ProtagonistId)
{
	ActiveProtagonist = ProtagonistId;
}

bool UMagicCityGameInstance::SaveGameToSlot(const FString& SlotName, int32 UserIndex)
{
	UMagicCitySaveGame* SaveObj = Cast<UMagicCitySaveGame>(
		UGameplayStatics::CreateSaveGameObject(UMagicCitySaveGame::StaticClass()));
	if (!SaveObj)
	{
		return false;
	}

	SaveObj->SaveSlotName = SlotName;
	SaveObj->UserIndex = static_cast<uint32>(UserIndex);
	SaveObj->CurrentChapter = CurrentChapter;
	SaveObj->ActiveProtagonist = ActiveProtagonist;
	SaveObj->StoryFlags = StoryFlags;
	SaveObj->MarcusSuspicionLevel = MarcusSuspicionLevel;
	SaveObj->ValHeatLevel = ValHeatLevel;

	if (const APlayerController* PC = GetFirstLocalPlayerController())
	{
		if (const APawn* Pawn = PC->GetPawn())
		{
			SaveObj->SavedLocation = Pawn->GetActorLocation();
			SaveObj->SavedRotation = Pawn->GetActorRotation();
		}
	}

	return UGameplayStatics::SaveGameToSlot(SaveObj, SlotName, UserIndex);
}

bool UMagicCityGameInstance::LoadGameFromSlot(const FString& SlotName, int32 UserIndex)
{
	if (!UGameplayStatics::DoesSaveGameExist(SlotName, UserIndex))
	{
		return false;
	}

	UMagicCitySaveGame* Loaded = Cast<UMagicCitySaveGame>(
		UGameplayStatics::LoadGameFromSlot(SlotName, UserIndex));
	if (!Loaded)
	{
		return false;
	}

	CurrentChapter = Loaded->CurrentChapter;
	ActiveProtagonist = Loaded->ActiveProtagonist;
	StoryFlags = Loaded->StoryFlags;
	MarcusSuspicionLevel = Loaded->MarcusSuspicionLevel;
	ValHeatLevel = Loaded->ValHeatLevel;

	if (APlayerController* PC = GetFirstLocalPlayerController())
	{
		if (APawn* Pawn = PC->GetPawn())
		{
			Pawn->SetActorLocationAndRotation(Loaded->SavedLocation, Loaded->SavedRotation);
		}
	}

	return true;
}
